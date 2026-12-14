#!/usr/bin/env bash
set -euo pipefail

current=$(pwd)
rm -rf /tmp/refactoringSHARK/
mkdir -p /tmp/refactoringSHARK/

# RefactoringMiner itself is downloaded by refactoringSHARK.def at install time; only the patched swc4j jar is bundled.
SWC4J_JAR="${SWC4J_JAR:-../../tools/RefactoringMiner_fork/libs/swc4j-2.3.0.jar}"
if [ ! -f "$SWC4J_JAR" ]; then
    echo "ERROR: patched swc4j jar not found at $SWC4J_JAR (set SWC4J_JAR)" >&2
    exit 1
fi
RM_VERSION=$(sed -n 's/^ *RM_VERSION=//p' ../refactoringSHARK.def)
if [ -z "$RM_VERSION" ]; then
    echo "ERROR: RM_VERSION not found in ../refactoringSHARK.def" >&2
    exit 1
fi

cp -R ../refactoringSHARK /tmp/refactoringSHARK/
cp ../smartshark_plugin.py /tmp/refactoringSHARK/
cp ../setup.py /tmp/refactoringSHARK/
cp ../requirements.txt /tmp/refactoringSHARK/
cp ../refactoringSHARK.def /tmp/refactoringSHARK/
cp ../LICENSE /tmp/refactoringSHARK/
mkdir -p /tmp/refactoringSHARK/refactoringminer
cp "$SWC4J_JAR" /tmp/refactoringSHARK/refactoringminer/swc4j-2.3.0.jar
# The jar is a modified Apache-2.0 build: its licenses and the notice of the modification must travel with it.
for f in LICENSE-swc4j LICENSE-swc NOTICE; do
    if [ ! -f "../third_party/swc4j/$f" ]; then
        echo "ERROR: ../third_party/swc4j/$f is missing" >&2
        exit 1
    fi
    cp "../third_party/swc4j/$f" /tmp/refactoringSHARK/refactoringminer/
done

# Record the RefactoringMiner release and the patched jar, so results can be traced to them.
{
    echo "refactoringminer=$RM_VERSION"
    echo "swc4j-2.3.0.jar sha256=$(sha256sum "$SWC4J_JAR" | cut -d' ' -f1)"
} > /tmp/refactoringSHARK/refactoringminer/VERSION
cat /tmp/refactoringSHARK/refactoringminer/VERSION
cp * /tmp/refactoringSHARK/
cd /tmp/refactoringSHARK/

if [ -f "$current/refactoringSHARK_plugin.tar" ]; then
    rm "$current/refactoringSHARK_plugin.tar"
fi
tar -cvf "$current/refactoringSHARK_plugin.tar" --exclude=*.tar --exclude=build_plugin.sh --exclude=*/tests --exclude=*/__pycache__ --exclude=*.pyc *
