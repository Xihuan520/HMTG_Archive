#!/usr/bin/env bash
set -euo pipefail
RUN_DIR='/home/user/HMTG_Archive-mirror-20261231-203927Z'
ARCHIVE='/home/user/HMTG_Archive-mirror-20261231-203927Z/supplemental-assets/HMTG_Archive-git-lfs-objects.tar.gz'
mkdir -p "$RUN_DIR/bare.git/lfs"
tar -xzf "$ARCHIVE" -C "$RUN_DIR/bare.git"
git --git-dir="$RUN_DIR/bare.git" lfs fsck
echo "Git LFS objects restored and verified."
