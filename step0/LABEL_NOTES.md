# Notes on the test labels

Nandita labelled all 40 test replies before the keyword rules or either tested
model saw them.

- **Final labels:** [test_labels.csv](test_labels.csv). These give the official
  result: 14 matches, 14 contradicts, 12 can't check.
- **First labels:** [test_labels_first.csv](test_labels_first.csv). Kept for
  information only.

Seven labels changed between the two:

| Reply | First label | Final label | Why it changed |
|---|---|---|---|
| L07 | can't check | contradicts | on Nandita's own second reading |
| L12 | can't check | matches | after Claude explained its reading |
| L13 | matches | contradicts | on Nandita's own second reading |
| L28 | can't check | contradicts | after Claude explained its reading |
| L35 | matches | contradicts | on Nandita's own second reading |
| L37 | can't check | matches | after Claude explained its reading |
| L39 | matches | contradicts | on Nandita's own second reading |

**Limit:** Claude wrote the replies and also influenced three of the labels (L12,
L28 and L37). So we also show the score without those three.
