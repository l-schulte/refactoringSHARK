#!/usr/bin/env bash
set -euo pipefail

current=$(pwd)
rm -rf /tmp/refactoringSHARK/
mkdir -p /tmp/refactoringSHARK/

RM_DIST="${REFACTORMINER_DIST:-../../tools/RefactoringMiner_fork/build/install/RefactoringMiner}"
if [ ! -x "$RM_DIST/bin/RefactoringMiner" ]; then
    echo "ERROR: RefactoringMiner distribution not found at $RM_DIST (run ./gradlew installDist first)" >&2
    exit 1
fi

cp -R ../refactoringSHARK /tmp/refactoringSHARK/
cp ../smartshark_plugin.py /tmp/refactoringSHARK/
cp ../setup.py /tmp/refactoringSHARK/
cp ../requirements.txt /tmp/refactoringSHARK/
cp ../refactoringSHARK.def /tmp/refactoringSHARK/
cp -R "$RM_DIST" /tmp/refactoringSHARK/refactoringminer
cp * /tmp/refactoringSHARK/
cd /tmp/refactoringSHARK/

if [ -f "$current/refactoringSHARK_plugin.tar" ]; then
    rm "$current/refactoringSHARK_plugin.tar"
fi
tar -cvf "$current/refactoringSHARK_plugin.tar" --exclude=*.tar --exclude=build_plugin.sh --exclude=*/tests --exclude=*/__pycache__ --exclude=*.pyc *
