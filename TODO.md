# TODO

## DocumentTooLarge when storing a refactoring

Found in trial run 2 (2026-12-12), webpack execution 56, job 1670, commit `7d56aa4a8fd6769a97296bb16b46f58e4ab5deef`:

```
pymongo.errors.DocumentTooLarge: BSON document too large (37249450 bytes) - the connected server supports BSON document sizes up to 16793598 bytes.
  File "/refactoringSHARK/smartshark_plugin.py", line 41, in process_commit
  File "/refactoringSHARK/refactoringSHARK/database.py", line 66, in store_refactorings
```

- RefactoringMiner itself completes this commit (1,692 refactorings in 39 min on upstream master), so this is our problem, not upstream's.
- One `Refactoring` document is 37 MB, over MongoDB's 16 MB limit. Likely cause (not yet confirmed): the `hunks` list built in `mapping._resolve_hunks` becomes huge when a refactoring's locations touch many hunks of very large files.
- The exception aborts the whole batch; the commits after it are only processed by a re-run.

To do:
- [ ] find which refactoring is that large and what makes up its size (hunks, ce_state, description)
- [ ] decide how to store it within the limit (e.g. de-duplicate or reference hunks differently, or split the document), without dropping data silently
- [ ] if a document can still exceed the limit, fail loudly for that commit with a clear message instead of a bare pymongo error
