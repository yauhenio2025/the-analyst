# Results on the unseen texts (22 Dec 2026)

Rules, freeze and amendments: `PLAN.md`. Frozen version: commit 1341975. Texts not used in the design: Chen 2025 and Elling 2025 (logic); an article on Hegel's Concept of the Concept 2026, Castoriadis x3 and Márkus on ideology x4 (genealogy).

A win needs the same winner in both reading orders. `held1` and `held2` are two separate runs, each with its own one-shot reading.

| pair | judge | Chen | Elling | Hegel's Concept | Castoriadis | Márkus | won / split / lost |
|---|---|---|---|---|---|---|---|
| engine4 / plain1, held1 | Sonnet 5.6 | won | won | won | won | won | 5 / 0 / 0 |
| engine4 / plain1, held2 | Sonnet 5.6 | won | won | won | won | won | 5 / 0 / 0 |
| engine4 / plain1, held1 | Gemini 3.1 Pro | split | split | won | won | split | 2 / 3 / 0 |
| engine4 / plain1, held2 | Gemini 3.1 Pro | won | won | split | split | won | 3 / 2 / 0 |
| engine4 / plain4, held1 | Sonnet 5.6 | split | won | split | won | split | 2 / 3 / 0 |
| engine4 / plain4, held1 | Gemini 3.1 Pro | split | won | split | won | lost | 2 / 2 / 1 |
| engine1 / plain1, held1 | Sonnet 5.6 | won | split | won | won | lost | 3 / 1 / 1 |
| engine1 / plain1, held1 | Gemini 3.1 Pro | split | lost | won | won | lost | 2 / 1 / 2 |

**Passed by the rule**: with both judges the engine wins more than it loses against the one-shot prompt (10-0, 5-0), and it does not lose overall to the same calls without the moves (2-0, 2-1).

## What it supports

1. The run of four steps (draft, independent second reader, check that only rules, revision) beats one call.
2. ~~The moves add something on top, clearly on Elling and Castoriadis (both judges), and nothing or less than nothing on Márkus.~~ Withdrawn after Gemini 4 Neon and Astra 6.3 judged the same readings: see "Current judges" below.
3. Moves inside a single prompt are not a dependable cheap version.

## Checks

- Length: engine4 averages 3,000 words, plain1 2,844; engine4 won for Sonnet in two pairs where it was the shorter.
- Quotations of five words or more found word for word: engine4 510 of 521, plain1 454 of 472.
- Sonnet flagged 50 errors in engine4 and 64 in plain1 over the same 20 judgements. They are the judge's claims, not verified one by one.
- Judges' first-position effect: Gemini 19 first, 19 second, 2 ties.

## Limits

- Both judges are models. Astra 6.3 judged nothing (allowance used up); Gemini replaced it after Sonnet's verdicts were known, before its own.
- In held1 and held2 the engine starts from the one-shot reading it is compared with, so this measures what the later steps add to a draft, not two unrelated readings.
- Most margins are slight. Logic was tested on two texts.
- The owner's own blind reading of a Márkus pair outranks this table; see the last section for the verdict received.

## Cost

$87.65 for the whole study: Anthropic key $82.89, Gemini key $4.75. Astra ran on the ChatGPT login. Per reading: one-shot $0.30-0.65, about two minutes; full engine about $2.60 for an article and $4.70 for a set of essays including its draft, 10-14 minutes.
Readings, receipts with full prompts, and verdicts: `/home/evgeny/projects/the-analyst/data/study/reading_engines_2026_12_22/` (local, git-ignored).

## After the study: one run through the service's own code (22 Dec)

`logical_reading` on Chen 2025, called through `src/executor/reading_runner.py` on this machine with the real models: 542 seconds, $2.46, five calls, all finished normally. The findings list gave 11 rows; code found 20 of their 21 quotes in the article and dropped the row with the other one. The first attempt failed on the service's 120-second silence limit (see BUG_TRACKING, 2026-12-22); it cost $0.29 plus two abandoned Fable calls, at most about $2, whose use was not recorded. This run was not judged against anything: it shows that the service runs the flow, not how good the reading is.

## Current judges: Gemini 4 Neon and Astra 6.3 (22 Dec, Amendments 4 and 5)

The owner objected to Gemini 3.1 Pro as an old model. Neon and Astra 6.3 judged the same readings with the same prompt through OpenRouter, 30 judgements each. Pairs won / split / lost:

| pair | Sonnet 5.6 | Gemini 4 Neon | Astra 6.3 | (Gemini 3.1 Pro, replaced) |
|---|---|---|---|---|
| engine4 / plain1, ten pairs | 10 / 0 / 0 | 9 / 1 / 0 | 10 / 0 / 0 | 5 / 5 / 0 |
| engine4 / plain4, five pairs | 2 / 3 / 0 | 0 / 5 / 0 | 1 / 2 / 2 | 2 / 2 / 1 |

**By the letter of Amendment 5 the result is disputed**: Astra fails the second half of the rule (engine4 lost more pairs than it won against plain4). The dispute is about the moves. On the first half, engine against one-shot, no current judge preferred the one-shot reading in any pair.

- **The four steps beat one call.** 29 of 30 pairs, one split. Of the 59 single judgements for the engine, 28 were called clear and 31 slight.
- **The moves have no demonstrated value.** Over the three current judges: 3 won, 10 split, 2 lost. Neon chose whichever reading came second in all ten judgements, so it says nothing here. Astra's complaint on Hegel, Castoriadis and Márkus is that the version with moves reaches for outside genealogies and claims more than the passages show; it flagged about as many errors in both (45 and 41).
- Order of presentation: on engine4 / plain1 Neon chose the first reading 9 times and the second 11, Astra 10 and 10.
- Unchanged limits: the judges are models, the engine starts from the draft it is compared with, and the owner has not read the pair yet.

Cost: Neon $8.99 (about $5 was expected; its answers run about three times as long as 3.1 Pro's), Astra $13.63. Whole piece of work, study and service runs: $113-115, the range being the two abandoned Fable calls.

## The blind Márkus pair (22 Dec, key opened)

The owner pasted a written verdict on the pair (A = plain1, B = engine4, held1). It prefers **B, the full engine, "fairly narrowly"**, and calls A "the better essay". Its author had not seen the four source texts and does not say who they are, so it is not recorded as the owner's own reading unless the owner says so. It does not test the moves.

Its main objections, checked against Márkus:

- *B's count of the 1981 senses is shaky*: **does not hold.** The 1983 essay defines the third, critical-philosophical sense with the same words the 1981 article uses for its "deeper philosophical meaning" ("expressions of the active-practical life-situation of definite ... social agents").
- *A's explanation by autonomy is undercut by its own evidence*: **holds.** The two-sided formula is in the third sense already in 1983.
- *A says failure by one's own standards takes over from contradiction*: **holds in part.** The chapter still says epochal works "attempt to solve the contradictions manifest in the life of these societies".
- *Both treat as open a programme Márkus pursued elsewhere*: **holds, and is worse than the verdict says.** The 2011 chapter, one of the four supplied texts, refers in a footnote to "Why is There No Hermeneutics of Natural Sciences?" (Science in Context 1987, republished in the same volume). Sections 46-47 of that essay explain the norms of science from how the practice is historically constituted, against both relativism and universal anthropology. No Márkus reading or intermediate step in held1 (plain1, engine4, plain4) or held2 mentions it.

For the design: when a reading says an author left something undone, the check should look for the author's own references to other work in the supplied texts, and otherwise limit the claim to those texts.

## The check follows the author's own references (22-23 Dec)

One line was added to the check: where a claim says the author left something undone, look for the author's own references to other work on it, notes included, and otherwise limit the claim to the supplied text. The check and the revision were run again over the held1 and held2 Márkus drafts and findings, on the Claude login. **Both checks now find note 37** and limit the claim; neither finished essay calls the programme undeveloped without qualification, and held2 names the paper. These are the texts the fault was found on, so this shows the line works there and nothing about other texts. The two essays run to about 3,800 and 3,400 words. They were not judged against the earlier ones.

## Three engines without moves (23 Dec)

`conceptual_reading`, `dialectical_reading` and `evidential_reading` are one expert request each, run in the four steps with the study's plain second reader (`plain4`). Each was run once through the service's `run_reading` on the Claude login, then compared with its own one-shot draft by Sonnet 5.6 in both orders:

| engine | text | verdict | quotes in the findings list |
|---|---|---|---|
| conceptual | Elling 2025 | won (slight, slight) | 24 of 24 found |
| dialectical | Zambrana 2025 | won (slight, slight) | 21 of 21 found |
| evidential | Riley, Privilege and Property (Austrian Lombardy) | won (clear, clear) | 20 of 20 found |

**What this is worth**: one text and one judge each, no tuning; Elling and Zambrana had been used earlier with other engines. It shows the steps carry over, not how large the gain is. The engines were not compared with the older engines on the same subjects (`concept_evolution`, `dialectical_structure`, `argument_architecture`), which are unchanged. Slip seen in reading: the evidential essay repeats the draft's "large tenants" where the article has "larger middle tenants".

Cost: nothing billed; these runs used the Claude subscription (`scripts/readings_on_subscription.py`).
