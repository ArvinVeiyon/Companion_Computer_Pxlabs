---
name: update_docs_in_place
description: "Docs are UPDATED IN PLACE — never rewrite/condense a doc, never drop images, sections or detail; any removal needs the operator's OK with a list"
metadata:
  type: feedback
---

Existing documents are only ever UPDATED in place: correct stale facts where they stand, add new
sections. ⛔ Never rewrite/condense a whole doc, never remove images, tables, code blocks or
sections, never turn an embedded image into a link.

**Why:** 2026-12-12 I rewrote `codex-work/system_companion.md` 1456 → 489 lines for a "make it up
to date" request; it dropped the wiring images (as embeds) and a lot of detail, and the operator
could not tell what had gone. He said: "we always do update to existing documents only".

**How to apply:** "clean up / archive unwanted" = move whole superseded FILES to `archive/` (fine),
not cut content out of live docs. If something inside a doc truly looks obsolete, list it and ASK
before removing. Always tell the operator exactly what was removed or moved.
