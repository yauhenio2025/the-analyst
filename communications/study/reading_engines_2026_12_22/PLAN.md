# Reading engines: genealogy and logic rebuilt (plan and test rules, 2026-12-22)

Owner, 2026-12-22: bring the logic and genealogy engines to standard, change anything needed (flows, how engines are defined and invoked), then see whether they beat one-shot prompts; if they do, extend to the rest. Branch `feat/reading-shape-2026-12-22`; nothing here is deployed.

## Why the current engines lose to a plain prompt on single texts (pilot, 22 Dec)

1. The definition is a form: six sections to fill, so space goes to keywords, edition dates, lists of givens.
2. Questions are asked section by section; the winning findings join distant passages (Harris: argument 2 says Honneth has no criterion, argument 8 describes him using one).
3. The source-only rule bars what a strong model knows, which genealogy needs (the *Grundrisse*, Rose's last chapter).
4. Reading, listing and writing happen in one call, so weak findings are printed beside strong ones.
5. The check corrects the list and leaves the prose, so rejected claims stay in the text the reader sees.
What the engines did add: footnote concessions, divergences between near-identical passages, fewer missed qualifications.

## Design A (this session, Opus 5.6; written before reading Fable 5.2's)

An engine is **a set of moves, a set of tests, and a reach**, not a set of sections.
- *Move*: an operation on the text that produces a finding (what to set against what), with the false find it tends to produce.
- *Test*: what a finding must survive before anyone reads it.
- *Reach*: how far outside knowledge may be used and how it is marked.

Run: **read** (Opus 5.6, free, returns notes, not an essay) → **hunt** (Opus 5.6, same text and its own notes, applies the moves, returns only new or sharper findings) → **test** (Astra 6.3, tries to defeat each finding from the source, narrows or rejects it, ranks the survivors) → **write** (Opus 5.6, text plus survivors, an essay built on the strongest few; the rest go in an appendix). Records: `genealogy.yaml`, `logic.yaml` in this folder.

Deleted: section briefs, row quotas, answer shapes per dimension, id markers in the prose, the text-only rule for outside knowledge.

## Test rules (fixed before any held-out text is run)

- Development texts, seen already: Zambrana, Harris, Deutschmann x3. All tuning happens here.
- Held-out texts: logic — Chen 2025, Elling 2025; genealogy — Hegel's Concept of the Concept 2026, Castoriadis x3, Márkus on ideology x4 (1981, 1983, 1987, the later essay). Each is run once with frozen prompts.
- Arms: `plain1` (one-shot expert prompt, Opus 5.6); `plain4` (same four calls and models as the engine, no moves or tests: "look again for what you missed", "check these against the source"); `engine4`.
  `engine4` against `plain1` answers the owner's question. `engine4` against `plain4` shows whether the method content matters or only the extra calls.
- Judging: whole readings as a reader gets them, no id markers, similar length limits. Sonnet 5.6 and Astra 6.3, both orders, blind. A win for a case needs the same winner in both orders; otherwise split.
- Pass: `engine4` wins more cases than it loses against `plain1` with both judges, and does not lose to `plain4`. Anything else is reported as not passed.
- Judges are models, two of them related to the writers. The owner reads the Márkus pair blind; that reading outranks the judges.

## Phases

1. Two independent designs (A above; Fable 5.2's in `../DESIGN_reading_engines_FABLE_2026-12-22.md`), merged into the two records.
2. Runner `scripts/study_reading_engines_2026_12_22.py`: resumable, one receipt per call (model, tokens, cost, seconds, full prompt and answer), hard cap $60 on the API key.
3. Development on the three seen cases, at most two rounds; then freeze (hash the records here).
4. Held-out run and judging; results in `RESULTS.md`.
5. If passed: add the shape to `src/operationalizations/schemas.py`, a composer beside `src/stages/process_composer.py`, a runner beside `run_oneshot_checked` in `src/executor/process_runner.py`, tests, FEATURES and CHANGELOG; rebuild `intellectual_genealogy` on it. Deploying to the live service waits for the owner's word.

---

# Amendment 1 (22 Dec, after development round 1; no held-out text run or read)

**Round 1 result** (design A, version A1, commit dc54d44; Harris and Zambrana; Sonnet 5.6 judging, both orders, all margins slight): against the one-shot prompt, split on both; against four plain calls, split on Harris, won on Zambrana. Not better than one-shot.

**Why.** (1) The check rewrote, merged and ranked the findings, and sharp ones came back bland or vanished. (2) The essay was told to build on "the findings that matter most", bent them to one thesis and dropped the rest; the judge credited the one-shot reading with more distinct, checkable points. (3) The second step saw the first reading's notes, so both looked the same way.

**Fable 5.2's independent design** (`../DESIGN_reading_engines_FABLE_2026-12-22.md`) agrees on moves instead of dimensions, outside knowledge for genealogy, and a check of the prose. Taken from it: a whole draft reading first; the second reader working in parallel without seeing it; a check that rules with the passage in view and leaves the decision to the writer; the finding definition; code that aligns repeated passages; several of the moves; a one-call arm with the moves; repeated runs, since two runs of one prompt differ about as much as the arms did.

**Version 2.** `shared.yaml` holds what all engines share, `genealogy.yaml` and `logic.yaml` a question and moves.
1. Draft: the plain one-shot reading itself (Opus 5.6).
2. Second reader (Fable 5.2), not shown the draft: every move over the whole source; for several works, the passages code found they share.
3. Check (Opus 5.6, fresh): rules on the draft's claims and the findings, quoting the deciding passage. No softening, merging or ranking.
4. Revision (Opus 5.6): the draft made better, stronger findings taking the place of weaker ones, same length.

**Arms.** `plain1` one-shot; `engine1` the same single call with the engine's question and moves; `plain4` steps 1–4 with a plain second reader; `engine4` steps 1–4 with the moves. All four get the same writing instructions; `plain4` and `engine4` start from the same draft as `plain1`, so they measure what the steps add to it.

**Changes to the test rules.**
- Astra 6.3 no longer checks: the ChatGPT weekly allowance stands at 95% until 27 December and further use would draw on paid credits. It judges the held-out engine4/plain1 pairs once, as far as the allowance goes.
- Held-out texts are run twice (`held1`, `held2`). `engine4` against `plain1` in both runs; `plain4` and `engine1` in the first only.
- Pass, unchanged in substance: over the held-out case-runs `engine4` wins more than it loses against `plain1` with each judge, a win needing the same winner in both orders, and does not lose to `plain4`.
- Tuning ends with round 2. Any later change needs new held-out texts.
- API cap $70 in all (expected about $60, of which $4.72 is spent).
