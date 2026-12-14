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

Decision (2026-12-13): keep the `hunks` format; it is read by inducingSHARK and visualSHARK (`refactoring_lines()`), so storing it differently would mean changing them and pycoSHARK too. The size check and `skip_revisions` stay as safeguards:
- [x] a document over the server's limit fails the commit with a `MappingError` naming the commit, the refactoring and its size, before the commit's earlier results are cleared (`database.check_document_sizes`)
- [x] such commits can be excluded explicitly with `skip_revisions` / `--skip-revisions`; skipped commits are logged and counted
- [x] cause found (2026-12-13): a bug in `mapping._overlaps`, not the storage format. Its fourth case lacked `location_start <= hunk_end`, so every hunk ending before a location counted as overlapping it, and each location was linked to all hunks above it in its file. At `7d56aa4a` this gave one Extract Method 339,637 entries (37.25 MB); with the fix all 1,692 refactorings of the commit take 2.9 MB instead of 478.8 MB, the largest 0.21 MB. The `hunks` of all refactorings stored before the fix are wrong (trial runs 2 and 3; their database is a trial database). Fixed with a regression test.

## Missing index on `refactoring.commit_id`

Found in the re-run of 2026-12-13: the `refactoring` collection has only the `_id` index, so `clear_refactorings` (delete by `commit_id` and `detection_tool`, once per commit) scans the whole collection (1.2 million documents). With ~625 jobs at once, 464 such deletes ran in parallel, all MongoDB write tickets were taken and batches took ~32 instead of ~11 minutes (CPU time per batch unchanged). Created by hand at 17:29 CET on shadowfax: `db.refactoring.createIndex({commit_id: 1, detection_tool: 1})` (16 s); the write queue was gone right after.

To do:
- [x] create the index at plugin start (`database.ensure_refactoring_index`, idempotent `create_index` on `Refactoring._get_collection()`), so a fresh database does not hit the same slowdown; pycoSHARK's `Refactoring` model declares no indexes
