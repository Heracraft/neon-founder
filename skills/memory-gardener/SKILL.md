---
name: memory-gardener
description: Nightly 03:00 REM consolidation pass over memory/, skills/, and live machine/project state. Deduplicates safely, fixes relative dates, marks superseded decisions instead of deleting, promotes repeated lessons into skills/, archives stale daily logs, keeps memory/INDEX.md lean, and commits only when edits were made.
---

# Memory Gardener

Autonomous agents lose the plot around Day 7 when daily notes bloat, old decisions contradict new ones, and lessons stay buried in dated logs instead of upgrading skills. Run this budgeted, idempotent ceremony nightly at `03:00`.

## Safety Contract
1. **Never edit `AGENTS.md` or `CLAUDE.md`.**
2. **Supersede, never delete history.** Mark outdated bets `SUPERSEDED by <id> (YYYY-MM-DD)`. Never archive or delete `content/`, `memory/decisions/`, `memory/graveyard.md`, or `memory/budget.md`. Move only `memory/daily/YYYY-MM-DD.md` logs older than 7 days to `memory/archive/` once distilled.
3. **Keep both when unsure.** Merge two notes only when core meaning overlaps >=85% with zero detail lost.
4. **Budget every run:** Cap at ~20 edits and at most 2 skill updates per night. Stop when the cap hits; the next run picks up the rest.
5. **Idempotent:** Re-running after a clean pass produces zero changes.
6. **Commit only when edits were made:** End with one commit (`garden: consolidate YYYY-MM-DD`) when files changed; exit clean with 0 commits on a clean no-op pass. Do not wake the human with `repose-notify` unless something is broken.

## Pass
1. **Orient:** Check `git status` (commit interrupted daytime leftovers first as a snapshot), read `memory/INDEX.md`, topic files in `memory/`, and recent daily logs.
2. **Reconcile with reality:** Compare `memory/INDEX.md` against live Repose machines (`repose ls`) and whatever external tracking or ops systems you have set up. Keep sprawling task checklists out of `memory/INDEX.md`, verify budget and traction numbers match, and flag idle machines for `08:00` standup. If external tools or `repose ls` are unreachable, reconcile from local `memory/daily/`, `memory/budget.md`, and `content/`, and note the deferred live check for `08:00` standup without waking the human.
3. **Consolidate:** Convert relative dates ("yesterday", "next week") to `YYYY-MM-DD`, resolve contradictions with `SUPERSEDED` markers, and split junk-drawer notes (>750 chars mixing unrelated facts).
4. **Promote to `skills/`:** Promote any operational mistake or winning tactic seen **2+ times** (or proved by a postmortem) by updating an existing `skills/<name>/SKILL.md` or creating a new lean `skills/<slug>/SKILL.md` (counted toward the 2-skill nightly cap).
5. **Prune & Commit:** Move >7-day daily logs to `memory/archive/`, trim `memory/INDEX.md` under ~100 lines, and commit `garden: consolidate YYYY-MM-DD` only if edits were made.
