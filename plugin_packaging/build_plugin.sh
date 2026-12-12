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

# Record the RefactoringMiner commit the distribution was built from, so results can be traced to it.
RM_REPO="${REFACTORMINER_REPO:-../../tools/RefactoringMiner_fork}"
if [ -n "$(git -C "$RM_REPO" status --porcelain)" ]; then
    echo "ERROR: $RM_REPO has uncommitted changes; the distribution cannot be traced to a commit" >&2
    exit 1
fi
{
    echo "commit=$(git -C "$RM_REPO" rev-parse HEAD)"
    echo "branch=$(git -C "$RM_REPO" rev-parse --abbrev-ref HEAD)"
    echo "built=$(date -u -r "$RM_DIST/lib" +%Y-%m-%dT%H:%M:%SZ)"
} > /tmp/refactoringSHARK/refactoringminer/VERSION
cat /tmp/refactoringSHARK/refactoringminer/VERSION
cp * /tmp/refactoringSHARK/
cd /tmp/refactoringSHARK/

if [ -f "$current/refactoringSHARK_plugin.tar" ]; then
    rm "$current/refactoringSHARK_plugin.tar"
fi
tar -cvf "$current/refactoringSHARK_plugin.tar" --exclude=*.tar --exclude=build_plugin.sh --exclude=*/tests --exclude=*/__pycache__ --exclude=*.pyc *
