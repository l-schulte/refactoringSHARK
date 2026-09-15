# refactoringSHARK

Python plugin for [SmartSHARK](https://github.com/smartshark) that collects refactorings detected by
[RefactoringMiner](https://github.com/tsantalis/RefactoringMiner) at a revision. It supports the languages
RefactoringMiner parses, including JavaScript and TypeScript.

## Requirements

- Python 3
- `pycoSHARK` (`mongoengine`, `pymongo`)
- Java 21+ and an extracted RefactoringMiner distribution (built with `./gradlew distZip`), pointed to by `REFACTORMINER_HOME` or `--refactoringminer-home`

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
