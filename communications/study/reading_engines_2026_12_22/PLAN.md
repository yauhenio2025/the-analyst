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
