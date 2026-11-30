---
type: Decision Record
title: The visible name is Good Places
description: The app is called Good Places for users; Taberna stays the code name of the repository and the app id.
tags: [decision, naming, metadata]
generated: { by: claude-code/2.1.330, at: 2026-11-30T22:00:00Z }
sources:
  - id: issue-1
    resource: https://github.com/nexumia-de/taberna/issues/1#issuecomment-7262046067
    title: Issue #1, the owner's answers (2026-11-29)
---

# Status

Accepted (2026-11-29) by the owner in issue #1.[^issue-1] Suggested
alternatives were "Rated Places", "Place Ratings" and "Top Spots".

# Decision

- Visible name: **Good Places** (`Name` in the `.desktop` file, `<name>`
  in the metainfo, window title, About dialog).
- Code name **Taberna** stays for the repository, the Python package and
  the app id `de.nexumia.Taberna`, which never changes after the first
  release ([app names](https://github.com/nexumia-de/phosh-toolkit/blob/main/docs/decisions/app-names.md)).
- `data/` already uses the name; nothing has to change there.

[^issue-1]: Issue #1, the owner's answers (2026-11-29)
