#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STAGE_DIR="/tmp/refactoringSHARK_plugin"

# RefactoringMiner itself is downloaded by refactoringSHARK.def at install time; only the patched swc4j jar is bundled.
SWC4J_JAR="${SWC4J_JAR:-$ROOT_DIR/../tools/RefactoringMiner_fork/libs/swc4j-2.3.0.jar}"
if [ ! -f "$SWC4J_JAR" ]; then
    echo "ERROR: patched swc4j jar not found at $SWC4J_JAR (set SWC4J_JAR)" >&2
    exit 1
fi
RM_VERSION=$(sed -n 's/^ *RM_VERSION=//p' "$ROOT_DIR/refactoringSHARK.def")
if [ -z "$RM_VERSION" ]; then
    echo "ERROR: RM_VERSION not found in $ROOT_DIR/refactoringSHARK.def" >&2
    exit 1
fi

rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR/refactoringminer"
cp -R "$ROOT_DIR/refactoringshark" "$STAGE_DIR/"
cp "$ROOT_DIR/pyproject.toml" "$STAGE_DIR/"
cp "$ROOT_DIR/LICENSE" "$STAGE_DIR/"
cp "$ROOT_DIR/refactoringSHARK.def" "$STAGE_DIR/"
cp "$SCRIPT_DIR/"* "$STAGE_DIR/"
cp "$SWC4J_JAR" "$STAGE_DIR/refactoringminer/swc4j-2.3.0.jar"
# The jar is a modified Apache-2.0 build: its licenses and the notice of the modification must travel with it.
for f in LICENSE-swc4j LICENSE-swc NOTICE; do
    cp "$ROOT_DIR/third_party/swc4j/$f" "$STAGE_DIR/refactoringminer/"
done

# Record the RefactoringMiner release and the patched jar, so results can be traced to them.
{
    echo "refactoringminer=$RM_VERSION"
    echo "swc4j-2.3.0.jar sha256=$(sha256sum "$SWC4J_JAR" | cut -d' ' -f1)"
} > "$STAGE_DIR/refactoringminer/VERSION"
cat "$STAGE_DIR/refactoringminer/VERSION"

cd "$STAGE_DIR"
tar -cvf "$SCRIPT_DIR/refactoringSHARK_plugin.tar" \
    --exclude="*.tar" \
    --exclude="build_plugin.sh" \
    --exclude="*/__pycache__" \
    --exclude="*.pyc" \
    *
