#!/usr/bin/env bash
# HMTG_Archive append-only complete mirror runner.
# Existing target refs/releases/assets are never deleted or force-pushed.
set -euo pipefail

UPSTREAM="YuanChu-Tec/HMTG_Archive"
TARGET="Xihuan520/HMTG_Archive"
REPO="HMTG_Archive"
STAMP="$(date -u +%Y%m%d-%H%M%SZ)"
RUN_DIR="${1:-/home/user/HMTG_Archive-mirror-${STAMP}}"
mkdir -p "${RUN_DIR}/scripts" "${RUN_DIR}/logs"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp -f "${SCRIPT_DIR}/hmtg_patch.py" "${RUN_DIR}/scripts/hmtg_patch.py"
cp -f "${SCRIPT_DIR}/hmtg_finalize.py" "${RUN_DIR}/scripts/hmtg_finalize.py"
cp -f "${SCRIPT_DIR}/hmtg-run-full-mirror.sh" "${RUN_DIR}/scripts/hmtg-run-full-mirror.sh"

GENERIC_SRC="/home/user/mirror-automation/full_github_mirror.py"
GENERIC_DST="${RUN_DIR}/scripts/hmtg_full_github_mirror.py"
cp -f "${GENERIC_SRC}" "${GENERIC_DST}"
python3 "${RUN_DIR}/scripts/hmtg_patch.py" "${GENERIC_DST}" "${GENERIC_DST}"

export PATH="${HOME}/.local/bin:${PATH}"
export GIT_TERMINAL_PROMPT=0
export GIT_LFS_SKIP_SMUDGE=1

if ! git lfs version >/dev/null 2>&1; then
  LFS_VERSION="$(gh api repos/git-lfs/git-lfs/releases/latest --jq '.tag_name')"
  LFS_VER_NUM="${LFS_VERSION#v}"
  INSTALL_DIR="/home/user/.cache/hmtg-git-lfs-${LFS_VER_NUM}-${STAMP}"
  mkdir -p "${INSTALL_DIR}"
  curl -fL --retry 4 --retry-delay 3 \
    "https://github.com/git-lfs/git-lfs/releases/download/${LFS_VERSION}/git-lfs-linux-amd64-v${LFS_VER_NUM}.tar.gz" \
    -o "${INSTALL_DIR}/git-lfs.tar.gz"
  tar -xzf "${INSTALL_DIR}/git-lfs.tar.gz" -C "${INSTALL_DIR}" --strip-components=1
  mkdir -p "${HOME}/.local/bin"
  install -m 0755 "${INSTALL_DIR}/git-lfs" "${HOME}/.local/bin/git-lfs"
  echo "installed git-lfs ${LFS_VERSION} at ${HOME}/.local/bin/git-lfs"
fi

git lfs version

BARE="${RUN_DIR}/bare.git"
if [[ ! -d "${BARE}" ]]; then
  git init --bare "${BARE}"
fi
git --git-dir="${BARE}" remote remove origin 2>/dev/null || true
git --git-dir="${BARE}" remote add origin "https://github.com/${UPSTREAM}.git"

# Fresh run directories have no prior refs to overwrite.  The generic script
# additionally snapshots all old local refs before a ref update.
git --git-dir="${BARE}" fetch --tags origin \
  '+refs/heads/*:refs/heads/*' \
  '+refs/tags/*:refs/tags/*'

git --git-dir="${BARE}" lfs install --local
echo "fetching all Git LFS objects"
git --git-dir="${BARE}" lfs fetch origin --all

set +e
python3 "${GENERIC_DST}" \
  --up "${UPSTREAM}" \
  --target "${TARGET}" \
  --repo "${REPO}" \
  --run-root /home/user \
  --run-dir "${RUN_DIR}" 2>&1 | tee "${RUN_DIR}/logs/generic-mirror.log"
GENERIC_RC="${PIPESTATUS[0]}"
set -e

echo "generic mirror exit code: ${GENERIC_RC}"
if [[ "${GENERIC_RC}" -ne 0 && "${GENERIC_RC}" -ne 2 ]]; then
  echo "fatal: generic mirror failed; run dir preserved at ${RUN_DIR}" >&2
  exit "${GENERIC_RC}"
fi

python3 "${RUN_DIR}/scripts/hmtg_finalize.py" "${RUN_DIR}" 2>&1 | tee "${RUN_DIR}/logs/finalize.log"

echo "HMTG_MIRROR_RUN_DIR=${RUN_DIR}"
echo "HMTG_MIRROR_COMPLETE"
