---
name: memory-gardener
description: Nightly 03:00 REM consolidation pass over memory/, skills/, and live Kaneo/worker state. Deduplicates safely, fixes relative dates, marks superseded decisions instead of deleting, promotes repeated lessons into skills/, archives stale daily logs, keeps memory/INDEX.md lean, and commits cleanly.
---

# Memory Gardener

Autonomous agents lose the plot around Day 7 when daily notes bloat, old decisions contradict new ones, and lessons stay buried in dated logs instead of upgrading skills. Run this budgeted, idempotent ceremony nightly at `03:00`.

## Safety Contract
1. **Never edit `AGENTS.md` or `CLAUDE.md`.**
2. **Supersede, never silently delete.** Mark outdated bets `SUPERSEDED by <id> (YYYY-MM-DD)` rather than erasing history. Archive daily logs older than 7 days to `memory/archive/` once distilled.
3. **Default to keeping both when unsure.** Merge two notes only when core meaning overlaps >=85% with zero detail lost.
4. **Budget every run:** Cap at ~20 edits and at most 2 skill updates per night. Stop cleanly if more remains; the next run will pick it up.
5. **Idempotent:** Re-running immediately after a clean pass should produce zero changes.
6. **Commit every pass:** End with one clean commit (`garden: consolidate YYYY-MM-DD`). Do not wake the human with `repose-notify` unless something is actually broken.

## Pass
1. **Orient:** Check `git status` (commit any interrupted daytime leftovers first as a snapshot), read `memory/INDEX.md`, topic files in `memory/`, and recent daily logs.
2. **Reconcile with reality:** Compare `memory/INDEX.md` against Kaneo and live Repose workers. Strip task-level status out of Markdown (Kaneo owns tasks), verify budget/traction numbers match, and flag idle workers for `08:00` standup.
3. **Consolidate:** Convert relative dates ("yesterday", "next week") to `YYYY-MM-DD`, resolve contradictions via `SUPERSEDED` markers, and split any junk-drawer notes (>750 chars mixing unrelated facts).
4. **Promote to `skills/`:** Any operational mistake or winning tactic seen **2+ times** (or proved by a postmortem) gets promoted as a surgical update into the relevant `skills/<name>/SKILL.md`.
5. **Prune & Commit:** Move >7-day daily logs to `memory/archive/`, trim `memory/INDEX.md` back under ~100 lines, and commit `garden: consolidate YYYY-MM-DD`.
