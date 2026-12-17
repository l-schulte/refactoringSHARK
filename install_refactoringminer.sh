#!/usr/bin/env bash
# Install the RefactoringMiner release with our patched swc4j into /opt/refactoringminer.
# Used by refactoringSHARK.def and the Containerfile. Expects third_party/swc4j next to this script.
set -euo pipefail

RM_VERSION=3.2.1
RM_SHA256=71d4cfaaea9bc4f5497d1244ebfd59d8e765341eb6652df1a8d869ab8b0d2721
SWC4J_RELEASE=v2.3.0-smartshark.1
SWC4J_JAR=swc4j-2.3.0.jar
SWC4J_SHA256=ae8930853de304dea46293c02f1670003508f7d3baf62132f8f66939f4fcc716

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET=/opt/refactoringminer
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

curl -fsSL -o "$TMP/RefactoringMiner.zip" \
    "https://github.com/tsantalis/RefactoringMiner/releases/download/${RM_VERSION}/RefactoringMiner-${RM_VERSION}.zip"
echo "${RM_SHA256}  $TMP/RefactoringMiner.zip" | sha256sum -c -
curl -fsSL -o "$TMP/$SWC4J_JAR" \
    "https://github.com/smartshark/swc4j/releases/download/${SWC4J_RELEASE}/${SWC4J_JAR}"
echo "${SWC4J_SHA256}  $TMP/$SWC4J_JAR" | sha256sum -c -

unzip -q "$TMP/RefactoringMiner.zip" -d "$TMP/rm"
mv "$TMP/rm/RefactoringMiner-${RM_VERSION}" "$TARGET"
chmod +x "$TARGET/bin/RefactoringMiner"

# Replace swc4j with our patched build (fixes in the bundled swc ECMAScript parser). It holds the classes and
# the linux-x86_64 native library, so the upstream platform jars are removed: otherwise two jars would carry
# the same native library and the classpath order would decide which one is loaded.
rm "$TARGET"/lib/swc4j-*.jar
install -m 644 "$TMP/$SWC4J_JAR" "$TARGET/lib/$SWC4J_JAR"

# The jar is a modified Apache-2.0 build: its licenses and the notice of the modification must travel with it.
mkdir -p "$TARGET/licenses/swc4j"
cp "$SCRIPT_DIR"/third_party/swc4j/{LICENSE-swc4j,LICENSE-swc,NOTICE} "$TARGET/licenses/swc4j/"

# Record the RefactoringMiner release and the patched jar, so results can be traced to them.
{
    echo "refactoringminer=$RM_VERSION"
    echo "swc4j=$SWC4J_RELEASE $SWC4J_JAR sha256=$SWC4J_SHA256"
} > "$TARGET/VERSION"
cat "$TARGET/VERSION"
