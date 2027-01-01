#!/usr/bin/env python3
"""Upload HMTG supplemental archives and record unavailable attachments.

This script is append-only: it never deletes remote release assets or local
artifacts.  Existing release files are replaced only with --clobber.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

UPSTREAM = "YuanChu-Tec/HMTG_Archive"
TARGET = "Xihuan520/HMTG_Archive"
REPO = "HMTG_Archive"


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def gh_token() -> str | None:
    """Read a token without printing it; supports older gh CLI without `auth token`."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token.strip()
    hosts = Path.home() / ".config" / "gh" / "hosts.yml"
    if hosts.exists():
        text = hosts.read_text(encoding="utf-8", errors="ignore")
        match = re.search(
            r"^\s*(?:oauth_token|token)\s*:\s*['\"]?([^'\"\s#]+)",
            text,
            re.MULTILINE,
        )
        if match:
            return match.group(1).strip()
    return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str], cwd: Path | None = None, check: bool = True,
        timeout: int = 3600) -> subprocess.CompletedProcess:
    p = subprocess.run([str(x) for x in cmd], cwd=str(cwd) if cwd else None,
                       text=True, capture_output=True, timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError(
            f"command failed {p.returncode}: {' '.join(map(str, cmd))}\n"
            f"stdout={p.stdout[-2000:]}\nstderr={p.stderr[-3000:]}"
        )
    return p


def gh_json(path: str) -> Any:
    p = run(["gh", "api", path])
    return json.loads(p.stdout)


def save_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def download(url: str, dst: Path, token: str | None = None) -> dict[str, Any]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size > 0:
        return {"url": url, "path": str(dst), "status": "cached",
                "size": dst.stat().st_size, "sha256": sha256(dst)}
    part = dst.with_name(dst.name + ".part")
    cmd = ["curl", "-fL", "--retry", "5", "--retry-delay", "3",
           "--connect-timeout", "20", "--max-time", "1800",
           "-A", "hmtg-mirror-finalizer/1.0", "-o", str(part)]
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    cmd.append(url)
    last = ""
    for attempt in range(4):
        p = run(cmd, check=False, timeout=1900)
        if p.returncode == 0 and part.exists() and part.stat().st_size > 0:
            # GitHub source archives are gzip.  Preserve an HTML/error body as
            # evidence instead of pretending it is an archive.
            with part.open("rb") as f:
                magic = f.read(2)
            if magic != b"\x1f\x8b":
                failed = dst.with_name(dst.name + f".not-gzip-{int(time.time())}")
                part.rename(failed)
                last = f"downloaded content is not gzip; evidence={failed}"
            else:
                part.rename(dst)
                return {"url": url, "path": str(dst), "status": 200,
                        "size": dst.stat().st_size, "sha256": sha256(dst)}
        last = (p.stderr or p.stdout or "").strip()[-1000:]
        time.sleep(3 + attempt * 4)
    failed = dst.with_name(dst.name + f".failed-{int(time.time())}")
    if part.exists():
        part.rename(failed)
    return {"url": url, "status": "failed", "error": last,
            "partial_evidence": str(failed) if failed.exists() else None}


def make_lfs_archive(run_dir: Path, out_dir: Path) -> dict[str, Any]:
    bare = run_dir / "bare.git"
    lfs_dir = bare / "lfs"
    records: dict[str, Any] = {"available": lfs_dir.exists()}
    if not lfs_dir.exists():
        records["error"] = "bare Git LFS cache directory does not exist"
        save_json(out_dir / "git-lfs-manifest.json", records)
        return records

    ls = run(["git", "lfs", "ls-files", "--all"], cwd=bare, check=False)
    (out_dir / "git-lfs-files.txt").write_text(ls.stdout, encoding="utf-8")
    records["ls_files_returncode"] = ls.returncode
    records["ls_files_stderr"] = ls.stderr[-2000:]
    records["file_count"] = len([x for x in ls.stdout.splitlines() if x.strip()])

    archive = out_dir / f"{REPO}-git-lfs-objects.tar.gz"
    restore_script = out_dir / "RESTORE-LFS-OBJECTS.sh"
    restore_script.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        f"RUN_DIR={str(run_dir)!r}\n"
        f"ARCHIVE={str(archive)!r}\n"
        'mkdir -p "$RUN_DIR/bare.git/lfs"\n'
        'tar -xzf "$ARCHIVE" -C "$RUN_DIR/bare.git"\n'
        'git --git-dir="$RUN_DIR/bare.git" lfs fsck\n'
        'echo "Git LFS objects restored and verified."\n',
        encoding="utf-8",
    )
    restore_script.chmod(0o755)

    if not archive.exists():
        # Only the object store is needed.  Temporary transfer files and lock
        # metadata are not required to restore a read-only offline mirror.
        with tarfile.open(archive, "w:gz", compresslevel=6) as tf:
            tf.add(lfs_dir / "objects", arcname="lfs/objects")
    records.update({
        "archive": str(archive),
        "restore_script": str(restore_script),
        "size": archive.stat().st_size,
        "sha256": sha256(archive),
    })
    save_json(out_dir / "git-lfs-manifest.json", records)
    return records


def download_tags(run_dir: Path, out_dir: Path, token: str | None) -> list[dict[str, Any]]:
    """Download one pristine archive per distinct tag tree.

    HMTG1.0.2/HMTG1.0.3/HMTG1.0.4 all point at the same commit, so uploading
    three multi-hundred-MiB tarballs would be redundant.  Every tag-to-commit
    mapping is still recorded and the complete Git bundle preserves all refs.
    """
    tag_dir = out_dir / "tag-source-archives"
    tag_dir.mkdir(parents=True, exist_ok=True)
    bare = run_dir / "bare.git"
    refs = run([
        "git", "--git-dir", str(bare), "for-each-ref",
        "refs/tags", "--format=%(refname:short)%09%(objectname)",
    ]).stdout.splitlines()
    tag_commits: dict[str, str] = {}
    for line in refs:
        if "\t" in line:
            tag, sha = line.split("\t", 1)
            tag_commits[tag] = sha.strip()

    groups: dict[str, list[str]] = {}
    for tag, sha in sorted(tag_commits.items()):
        groups.setdefault(sha, []).append(tag)

    preferred = sorted(
        tag for tags in groups.values() for tag in tags
    )[-1:]
    results: list[dict[str, Any]] = []

    for sha, tags in sorted(groups.items()):
        canonical_tag = sorted(tags)[-1]
        if canonical_tag not in preferred:
            canonical_tag = sorted(tags)[0]
        safe = canonical_tag.replace("/", "_")
        dst = tag_dir / f"{REPO}-{safe}-{sha[:12]}.tar.gz"
        url = f"https://api.github.com/repos/{UPSTREAM}/tarball/{canonical_tag}"
        rec: dict[str, Any] = {
            "commit": sha,
            "tags": tags,
            "canonical_tag": canonical_tag,
            "url": url,
            "downloaded_for": canonical_tag,
            "duplicate_tag_archives_skipped": [t for t in tags if t != canonical_tag],
        }
        if dst.exists() and dst.stat().st_size > 0:
            rec.update({
                "status": "cached",
                "path": str(dst),
                "size": dst.stat().st_size,
                "sha256": sha256(dst),
            })
        else:
            rec.update(download(url, dst, token))
        results.append(rec)
        save_json(out_dir / "tag-source-archives.json", results)
    return results


def audit_missing_assets(run_dir: Path, token: str | None) -> dict[str, Any]:
    meta = run_dir / "work" / "mirror"
    releases = json.loads((meta / "github" / "releases.json").read_text())
    audit: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "upstream": UPSTREAM,
        "release_asset_audit": [],
        "fork_release_checks": [],
        "candidate_url_checks": [],
        "code_search": None,
        "conclusion": "",
    }

    missing = []
    for rel in releases:
        tag = rel.get("tag_name")
        assets = rel.get("assets") or []
        item = {
            "tag": tag,
            "release_id": rel.get("id"),
            "release_name": rel.get("name"),
            "draft": rel.get("draft"),
            "prerelease": rel.get("prerelease"),
            "assets": [{
                "name": a.get("name"), "id": a.get("id"),
                "size": a.get("size"), "state": a.get("state"),
                "download_count": a.get("download_count"),
                "browser_download_url": a.get("browser_download_url"),
            } for a in assets],
        }
        audit["release_asset_audit"].append(item)
        if not assets and not rel.get("draft"):
            missing.append(tag)

    # Forks are read-only evidence sources.  Do not copy fork repositories or
    # create issues/PRs in them; only inspect their published release assets.
    forks = gh_json(f"repos/{UPSTREAM}/forks?per_page=100")
    for fork in forks:
        full = fork.get("full_name")
        if not full:
            continue
        try:
            fr = gh_json(f"repos/{full}/releases?per_page=100")
            row = {"fork": full, "releases": []}
            for rel in fr:
                row["releases"].append({
                    "tag": rel.get("tag_name"),
                    "name": rel.get("name"),
                    "assets": [{
                        "name": a.get("name"),
                        "size": a.get("size"),
                        "download_url": a.get("browser_download_url"),
                    } for a in (rel.get("assets") or [])],
                })
            audit["fork_release_checks"].append(row)
        except Exception as e:
            audit["fork_release_checks"].append({"fork": full, "error": str(e)[:500]})

    # The v1.0.3 tag is known from git refs.  GitHub's release API says it has
    # no binary asset; these direct checks preserve the exact 404 evidence.
    for tag in missing:
        candidate = (
            f"https://github.com/{UPSTREAM}/releases/download/{tag}/{REPO}{tag}.hap"
        )
        curl_cmd = [
            "curl", "-sSIL", "--max-time", "60",
            "-o", "/dev/null", "-w",
            "%{http_code}\t%{url_effective}\t%{size_download}",
            candidate,
        ]
        if token:
            curl_cmd += ["-H", f"Authorization: Bearer {token}"]
        p = run(curl_cmd, check=False)
        audit["candidate_url_checks"].append({
            "tag": tag, "url": candidate,
            "http": p.stdout.strip(), "stderr": p.stderr.strip()[-500:],
        })

    # GitHub code search can reveal an independently attached copy, but it is
    # only a lead.  A file is not treated as recovered unless a valid download
    # and hash/manifest evidence are obtained.
    try:
        search = run([
            "gh", "api", "-H", "Accept: application/vnd.github+json",
            "search/code", "-f", "q=HMTG1.0.3.hap",
        ], check=False, timeout=120)
        audit["code_search"] = {
            "returncode": search.returncode,
            "stdout": search.stdout[:20000],
            "stderr": search.stderr[:2000],
        }
    except Exception as e:
        audit["code_search"] = {"error": str(e)[:1000]}

    same_commit_tags = []
    refs_file = meta / "github" / "git-refs-before-push.json"
    if refs_file.exists():
        refs = json.loads(refs_file.read_text())
        tag_shas = {
            tag: sha for ref, sha in refs.items()
            if ref.startswith("refs/tags/")
            for tag in [ref.removeprefix("refs/tags/")]
        }
        shas = set(tag_shas.values())
        same_commit_tags = sorted(tag for tag, sha in tag_shas.items() if sha == next(iter(shas)))
        audit["all_tags_point_to_same_commit"] = len(shas) == 1
        audit["tag_commits"] = tag_shas

    audit["conclusion"] = (
        "Official GitHub Releases for the listed tags have no binary asset. "
        "The tag source archives and Git history are preserved; if an external "
        "copy is later verified, place it in recovered-assets/ and rerun this "
        "finalizer. No unrelated or unverified binary was substituted."
        if missing else
        "All published non-draft releases have at least one asset."
    )
    audit["missing_asset_tags"] = missing
    audit["same_commit_tags"] = same_commit_tags
    out_dir = run_dir / "supplemental-assets"
    save_json(meta / "missing-assets-recovery.json", audit)
    save_json(out_dir / "missing-assets-recovery.json", audit)
    return audit


def upload_release(run_dir: Path, files: list[Path]) -> dict[str, Any]:
    stats_path = run_dir / "work" / "mirror" / "STATS.json"
    stats = json.loads(stats_path.read_text())
    tag = stats["release_tag"]
    uploaded = []
    for path in files:
        if not path.is_file() or path.stat().st_size == 0:
            continue
        log(f"uploading {path.name} ({path.stat().st_size} bytes)")
        p = run([
            "gh", "release", "upload", tag, str(path),
            "--repo", TARGET, "--clobber",
        ], timeout=7200)
        uploaded.append({
            "name": path.name, "size": path.stat().st_size,
            "sha256": sha256(path), "upload_stdout": p.stdout[-1000:],
        })
    return {"release_tag": tag, "uploaded": uploaded}


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {Path(__file__).name} RUN_DIR")
    run_dir = Path(sys.argv[1]).resolve()
    out_dir = run_dir / "supplemental-assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    token = gh_token()

    lfs = make_lfs_archive(run_dir, out_dir)
    tags = download_tags(run_dir, out_dir, token)
    missing = audit_missing_assets(run_dir, token)

    # Original HAP files are intentionally not Git blobs.  Preserve them at
    # release-asset paths and generate a checksum manifest for this supplement.
    original_dir = run_dir / "work" / "mirror" / "attachments" / "releases"
    original_records = []
    if original_dir.exists():
        for p in sorted(x for x in original_dir.rglob("*") if x.is_file()):
            rel = p.relative_to(original_dir)
            dst = out_dir / "original-release-assets" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() or dst.stat().st_size != p.stat().st_size:
                shutil.copy2(p, dst)
            original_records.append({
                "tag": rel.parts[0] if len(rel.parts) > 1 else "",
                "name": rel.name,
                "path": str(dst),
                "size": dst.stat().st_size,
                "sha256": sha256(dst),
            })
    save_json(out_dir / "original-release-assets.json", original_records)

    binary_files = [Path(x["path"]) for x in original_records if x.get("path")]
    binary_files += [Path(x["path"]) for x in tags if x.get("path")]
    if lfs.get("archive"):
        binary_files.append(Path(lfs["archive"]))

    metadata_files = [
        out_dir / "git-lfs-manifest.json",
        out_dir / "git-lfs-files.txt",
        out_dir / "tag-source-archives.json",
        out_dir / "missing-assets-recovery.json",
        out_dir / "original-release-assets.json",
        Path(lfs.get("restore_script", "")),
    ]

    notes = out_dir / "SUPPLEMENTAL-RELEASE-NOTES.md"
    notes.write_text(
        "# HMTG_Archive 补充归档\n\n"
        f"- 生成时间：{datetime.now(timezone.utc).isoformat()}\n"
        f"- 上游：https://github.com/{UPSTREAM}\n"
        f"- 镜像：https://github.com/{TARGET}\n"
        "- 原始 Release HAP 已按标签目录保留并直接上传。\n"
        "- 三个标签指向同一 Git 提交；仅上传一份去重后的原始标签源码包，标签映射见 `tag-source-archives.json`。\n"
        "- `HMTG-git-lfs-objects.tar.gz` 包含完整 Git LFS 对象，`RESTORE-LFS-OBJECTS.sh` 可恢复并执行 `git lfs fsck`。\n"
        "- `missing-assets-recovery.json` 记录 `HMTG1.0.3` 官方 Release 无附件、候选地址、fork Release 检查和代码搜索结果。\n"
        "- 所有文件均为新增或同名覆盖上传；没有删除既有 Release 资产。\n",
        encoding="utf-8",
    )
    metadata_files.append(notes)

    checksum_lines = []
    for path in binary_files + metadata_files:
        if path.is_file() and path.name != "SUPPLEMENTAL-SHA256SUMS.txt":
            checksum_lines.append(
                f"{sha256(path)}  {path.relative_to(out_dir).as_posix()}"
            )
    checksum_file = out_dir / "SUPPLEMENTAL-SHA256SUMS.txt"
    checksum_file.write_text("\n".join(sorted(checksum_lines)) + "\n", encoding="utf-8")

    files = [checksum_file] + binary_files + metadata_files
    files = [p for p in files if p and p.is_file()]

    upload = upload_release(run_dir, files)
    save_json(out_dir / "supplemental-upload.json", upload)

    # Append, rather than replace, the original Release body.
    release = gh_json(f"repos/{TARGET}/releases/tags/{upload['release_tag']}")
    current_body = release.get("body") or ""
    supplemental_marker = "## HMTG 补充归档"
    if supplemental_marker not in current_body:
        appended = current_body.rstrip() + "\n\n" + notes.read_text(encoding="utf-8")
        run([
            "gh", "api", "-X", "PATCH",
            f"repos/{TARGET}/releases/{release['id']}",
            "-f", f"body={appended}",
        ])

    # Also copy human-readable results into the requested chat project.
    report_dest = Path("/home/user/Doubao/chats/38463027843696642/HMTG_Archive-mirror-report")
    report_dest.mkdir(parents=True, exist_ok=True)
    for src in [
        run_dir / "work" / "MIRROR.md",
        run_dir / "report" / "VERIFY.json",
        out_dir / "missing-assets-recovery.json",
        out_dir / "SUPPLEMENTAL-SHA256SUMS.txt",
        out_dir / "supplemental-upload.json",
        out_dir / "SUPPLEMENTAL-RELEASE-NOTES.md",
        out_dir / "git-lfs-manifest.json",
        out_dir / "tag-source-archives.json",
        out_dir / "original-release-assets.json",
        out_dir / "RESTORE-LFS-OBJECTS.sh",
    ]:
        if src.exists():
            shutil.copy2(src, report_dest / src.name)

    print(json.dumps({
        "status": "completed",
        "run_dir": str(run_dir),
        "release_tag": upload["release_tag"],
        "original_assets": len(original_records),
        "tag_archives": len([x for x in tags if x.get("status") == 200 or x.get("status") == "cached"]),
        "lfs": lfs,
        "missing_tags": missing.get("missing_asset_tags"),
        "uploaded": len(upload["uploaded"]),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
