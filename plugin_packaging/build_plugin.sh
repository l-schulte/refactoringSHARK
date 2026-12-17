#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STAGE_DIR="/tmp/refactoringSHARK_plugin"

# RefactoringMiner and the patched swc4j jar are downloaded by install_refactoringminer.sh when the image is built.
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"
cp -R "$ROOT_DIR/refactoringshark" "$ROOT_DIR/third_party" "$STAGE_DIR/"
cp "$ROOT_DIR/pyproject.toml" "$ROOT_DIR/LICENSE" "$ROOT_DIR/refactoringSHARK.def" \
    "$ROOT_DIR/install_refactoringminer.sh" "$STAGE_DIR/"
cp "$SCRIPT_DIR/"* "$STAGE_DIR/"

cd "$STAGE_DIR"
tar -cvf "$SCRIPT_DIR/refactoringSHARK_plugin.tar" \
    --exclude="*.tar" \
    --exclude="build_plugin.sh" \
    --exclude="*/__pycache__" \
    --exclude="*.pyc" \
    *
