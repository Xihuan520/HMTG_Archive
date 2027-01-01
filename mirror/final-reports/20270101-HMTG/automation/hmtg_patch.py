#!/usr/bin/env python3
"""Apply HMTG-specific, append-only compatibility patches to generic mirror script."""
from __future__ import annotations

import sys
from pathlib import Path


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly 1 match, found {count}")
    return text.replace(old, new, 1)


def main(src: Path, dst: Path) -> None:
    text = src.read_text(encoding="utf-8")

    old_ignore = """        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        s = self.stats
        lines = [
"""
    new_ignore = """        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        s = self.stats

        # GitHub Git blobs reject files at/above 100 MiB.  Keep large upstream
        # binaries in the local metadata archive and upload them as Release
        # assets; ignore only their paths in the metadata Git commit.  Existing
        # .gitignore entries are retained and this operation is append-only.
        ignore_file = self.attach_dir / ".gitignore"
        existing_ignore = ignore_file.read_text(encoding="utf-8") if ignore_file.exists() else ""
        ignore_lines: list[str] = []
        for candidate in sorted(self.attach_dir.rglob("*")):
            if not candidate.is_file() or candidate == ignore_file:
                continue
            relative_to_meta = candidate.relative_to(self.meta).as_posix()
            entry = "/" + relative_to_meta
            is_large = candidate.stat().st_size >= 90 * 1024 * 1024
            is_binary_package = candidate.suffix.lower() in {
                ".hap", ".apk", ".aab", ".ipa", ".exe", ".msi", ".dmg",
                ".pkg", ".deb", ".rpm", ".zip", ".7z", ".rar", ".tar",
                ".gz", ".tgz", ".xz",
            }
            if (is_large or is_binary_package) and entry not in existing_ignore and entry not in ignore_lines:
                ignore_lines.append(entry)
        if ignore_lines:
            with ignore_file.open("a", encoding="utf-8") as fh:
                if existing_ignore and not existing_ignore.endswith("\\n"):
                    fh.write("\\n")
                fh.write(
                    "# Large release/package binaries are preserved in metadata "
                    "tarballs and GitHub Release assets, not Git blobs.\\n"
                )
                fh.write("\\n".join(ignore_lines) + "\\n")

        lines = [
"""
    text = replace_once(text, old_ignore, new_ignore, "attachment gitignore")

    old_lfs = """        # Set the target default branch without deleting any other branch.
        try:
            gh_json(
                f"repos/{self.tgt}", "PATCH",
                {"default_branch": self.default_branch},
            )
        except Exception as e:
            self.record_failure("set-default-branch", e)
"""
    new_lfs = """        # HMTG stores *.so and *.a through Git LFS.  The bare fetch above only
        # gets pointer files unless LFS objects were pre-fetched.  Push the
        # complete local LFS object store after all Git refs have been pushed.
        lfs_version = run(["git", "lfs", "version"], check=False, timeout=60)
        if lfs_version.returncode != 0:
            raise RuntimeError(
                "git-lfs is required for HMTG but is unavailable: "
                + (lfs_version.stderr or lfs_version.stdout)
            )
        run(["git", "lfs", "install", "--local"], cwd=self.bare, timeout=120)
        log("pushing all Git LFS objects to target")
        run(
            ["git", "lfs", "push", "target", "--all"],
            cwd=self.bare,
            timeout=7200,
        )

        # Set the target default branch without deleting any other branch.
        try:
            gh_json(
                f"repos/{self.tgt}", "PATCH",
                {"default_branch": self.default_branch},
            )
        except Exception as e:
            self.record_failure("set-default-branch", e)
"""
    text = replace_once(text, old_lfs, new_lfs, "lfs push")

    old_notes = """- `SHA256SUMS.txt`：归档校验值。
- `VERIFY.json`：远端引用、Release 资产和校验结果。
"""
    new_notes = """- `SHA256SUMS.txt`：归档校验值。
- `VERIFY.json`：远端引用、Release 资产和校验结果。
- 上游原始 Release 安装包（`.hap`）、各标签源码包、Git LFS 对象归档和缺失附件恢复记录由补充资产上传。
"""
    text = replace_once(text, old_notes, new_notes, "release notes")

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")
    print(f"patched {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(f"usage: {Path(__file__).name} SRC DST")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
