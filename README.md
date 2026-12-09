# refactoringSHARK

Python plugin for [SmartSHARK](https://github.com/smartshark) that collects refactorings detected by
[RefactoringMiner](https://github.com/tsantalis/RefactoringMiner) at a revision. It supports the languages
RefactoringMiner parses, including JavaScript and TypeScript.

## Requirements

- Python 3
- `pycoSHARK` (`mongoengine`, `pymongo`)
- Java 21+ and an extracted RefactoringMiner distribution (official releases starting with 3.2.0 or built with `./gradlew distZip`), pointed to by `REFACTORMINER_HOME` or `--refactoringminer-home`

## Usage

```
REFACTORMINER_HOME=/opt/refactoringminer python3 smartshark_plugin.py \
    --path <repository> --revision <sha> --url <repository-url> --project-name <project> \
    --db-hostname localhost --db-port 27017 --db-database smartshark --log-level DEBUG
```

## Notes

When a file is renamed, refactoringSHARK also registers the file's old path for hunk matching, but only for file
actions with mode `R`. Copy operations (mode `C`) are deliberately excluded, because a copy's hunks describe the new
file and matching the unchanged source path against them would attribute wrong lines to the refactoring.

A refactoring location whose file path is not among the commit's changed files raises an error instead of being
skipped silently; legitimate exceptions can be added to `MISSING_PATH_ALLOWLIST` in `refactoringSHARK/mapping.py`.

## Tests

The tests use `mongomock` and the persistent seeded repository `repos/refactoringSHARK_test_repo` for the
RefactoringMiner integration test.

```
REFACTORMINER_HOME=/opt/refactoringminer python3 -m unittest discover -v
```

## Container & SLURM Packaging

### Standalone Container

`Containerfile` builds a standalone runtime image on `python:3.9-slim-bookworm` with Java 21 JRE, `git`, and the patched `RefactoringMiner` distribution built from `tools/RefactoringMiner_fork`:

```bash
podman build -f refactoringSHARK_fork/Containerfile -t refactoringshark:local .
```

To test against a specific `pycoSHARK` branch or fork without editing `setup.py`, pass `--build-arg PYCOSHARK_SPEC="git+https://github.com/<user>/pycoSHARK.git@<ref>"`.

### serverSHARK / Apptainer Plugin

To package `refactoringSHARK` for `serverSHARK` on SLURM:

```bash
cd refactoringSHARK_fork/plugin_packaging && ./build_plugin.sh
```

* `install.sh` builds `refactoringSHARK.sif` from `refactoringSHARK.def` using Apptainer, storing state and cache under `/shared/$USER` and `/local/$USER`.
* `execute.sh` stages the repository into `/dev/shm` and runs `apptainer exec --no-home` on `refactoringSHARK.sif`. Set `PYCOSHARK_DEV=/path/to/pycoSHARK` to bind-mount a local `pycoSHARK` checkout for debugging.
* `plugin_packaging/info.json` configures SLURM defaults (`queue: "general"`, `cores_per_job: 2`, `time_limit: "06:00:00"`, `mem: "16G"`, `batch_size: 200`) so `serverSHARK` chunks revisions into batched SLURM jobs.
