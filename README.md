# refactoringSHARK

Collect refactorings for smartSHARK with [RefactoringMiner](https://github.com/tsantalis/RefactoringMiner).

refactoringSHARK runs RefactoringMiner on each revision of a repository and stores the detected refactorings in the `refactoring` collection, linked to the commit and to the hunks they touch. It supports all languages RefactoringMiner parses, including JavaScript and TypeScript.

## Requirements
- Python 3.10+ with the dependencies from `pyproject.toml` (including pycoSHARK >= 2.0.2)
- Java 21+ and an extracted RefactoringMiner distribution (a release, or built with `./gradlew distZip`), pointed to by `REFACTORMINER_HOME` or `--refactoringminer-home`

## Install
pycoSHARK is not on PyPI and has to be installed first; the revision we use is in the `Containerfile`.
```bash
python -m venv .
source bin/activate
pip install "pycoshark @ git+https://github.com/smartshark/pycoSHARK.git@<ref>"
pip install .
```

## Run tests
The tests use `mongomock`, installed with `pip install ".[test]"`, and run in GitHub Actions on every push and pull request. The RefactoringMiner integration test also needs `REFACTORMINER_HOME` and the test repository `repos/refactoringSHARK_test_repo` next to this checkout; it is skipped otherwise.
```bash
REFACTORMINER_HOME=/opt/refactoringminer python -m unittest discover -v
```

### Cached commits
`tests/cached_commits` holds real commits of open source projects: the file actions and hunks vcsSHARK stores for them, the refactorings RefactoringMiner reports (`NAME.json`), and the hunk links refactoringSHARK must store (`NAME.expected.json`). `tests/test_cached_commits.py` replays them without git, Java or MongoDB. To add a commit:

1. Run `RefactoringMiner -c REPO HASH -json RM.json`.
2. Run `python tests/record_commit.py` where vcsSHARK is installed, e.g. in its container (`--help` lists the arguments).
3. Run `python -m tests.test_cached_commits NAME`, check the links against `git diff -U0 --inter-hunk-context=1 -M PARENT HASH` (`PARENT` is the first parent), and save them as `NAME.expected.json`.

## Build smartSHARK plugin bundle for serverSHARK
`build_plugin.sh` bundles the plugin with our patched `swc4j-2.3.0.jar` (fixes in the swc ECMAScript parser; default path `../tools/RefactoringMiner_fork/libs/`, override with `SWC4J_JAR`), its licenses and a notice of the modification with links to the patched sources (`third_party/swc4j/`), and records the RefactoringMiner release and the jar's SHA-256 in `refactoringminer/VERSION`. RefactoringMiner itself is not bundled: `refactoringSHARK.def` downloads the release set in `RM_VERSION`, checks it against `RM_SHA256`, and replaces its swc4j jars with the patched one.
```bash
cd plugin_packaging
./build_plugin.sh
```

On the cluster, `install.sh` builds the Apptainer image `refactoringSHARK.sif` from `refactoringSHARK.def` (this needs internet access), and `execute.sh` runs a batch of revisions on a copy of the repository's `.git` in `/dev/shm`. The SLURM defaults (queue, cores, time limit, memory, batch size) are in `plugin_packaging/info.json`. The RefactoringMiner heap is set to 60 % of the job memory (`JAVA_OPTS=-XX:MaxRAMPercentage=60`).

A standalone image can be built with the `Containerfile`.

## Execution for smartSHARK
refactoringSHARK needs a checked out repository whose commits were already collected by vcsSHARK.
```bash
REFACTORMINER_HOME=/opt/refactoringminer python -m refactoringshark.main -U $DBUSER -P $DBPASS -H $DBHOST -p $DBPORT -DB $DBNAME -a $AUTHENTICATION_DB --path $PATH_TO_REPOSITORY -u $REPOSITORY_GIT_URI -pn $PROJECT_NAME -r $REVISION
```

`-r` takes a revision hash or a file with one hash per line; without it, all commits of the repository are processed. `--timeout` sets an optional timeout in seconds per commit.

`--skip-revisions` (serverSHARK argument `skip_revisions`) takes comma-separated full commit hashes that are not analyzed. Each hash must be a commit of the repository, otherwise the run fails. A skipped commit is logged as a warning and counted in the final `finished data extraction` line, and refactorings stored for it by an earlier run are deleted. Use it for commits that cannot be stored: a refactoring document larger than MongoDB's document limit (16 MB) makes the commit fail with an error naming the commit, the refactoring and its size, before the commit's earlier results are touched.

Before storing, refactoringSHARK deletes the refactorings it stored earlier for the same commit, so re-runs do not create duplicates. A refactoring location whose file is not among the commit's changed files raises an error instead of being skipped; known exceptions can be added to `MISSING_PATH_ALLOWLIST` in `refactoringshark/mapping.py`. Refactorings are stored with the `detection_tool` `rMiner`, the name inducingSHARK and visualSHARK select by.

The hunk links follow RefactoringMiner: a location before the commit (mode `D`) is linked to all hunks that contain its lines of the old file, a location after the commit (mode `A`) to all hunks that contain its lines of the new file. If a file was split, i.e. vcsSHARK stored several renames of it or a rename and copies, its old lines are in several diffs and the location is linked to the hunks in each of them. Copies of a file that still exists are not used for the old file, because its changes are in its own file action. For merge commits, only the changes against the first parent are used, as in RefactoringMiner.

## License
refactoringSHARK is licensed under the Apache License 2.0 (`LICENSE`). The plugin package also contains a modified build of swc4j (Apache License 2.0); see `third_party/swc4j/NOTICE`.
