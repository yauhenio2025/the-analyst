# Reading engines for genealogy and logic: a design (Fable, 2026-12-22)

`P/` is `/home/evgeny/projects/the-analyst/data/study/pilot_new_models_2026_12_22/`. I read all 18 engine-against-plain verdicts, the Harris and Zambrana sources with four readings of each, and two Deutschmann readings.

## 1. Diagnosis

The judge rewards claims that are true, specific and not obvious. The engine prompt spends a strong model's prose on obvious ones, in a fixed order. The plain prompt leaves it free to find the one thing the text does.

1. **A fixed order replaces the reading's own thesis.** `src/stages/process_composer.py:531` emits "What the reading contains, in order", and every engine reading uses those headings (`P/out/cop_zambrana__engine__fable52.md`: "1. The givens … 6. Judgment"). The judge: "much of it is inventory of givens, citations and brackets that adds little" (`P/grades/pair__cop_zambrana__engine__fable52__VS__plain__fable52`).

2. **Genealogy is denied its main resource.** The engine says "Attribute nothing beyond the text's own vocabulary" (`P/prompts/cop_zambrana.engine.sys.txt`). What won for plain Opus on Zambrana came from outside the text: Kant's "totality of conditions", the *Grundrisse* distinction, M-C-M′ fitting merchant's capital. The judge credited them: flagged as memory, and "these claims appear sound" (`pair__cop_zambrana__engine__opus56__VS__plain__opus56`).

3. **In logic the winner tests the arguments against each other; the engine tabulates them.** Plain Opus on Harris (clear, both orders) states the premise note 3 needs and shows, in the judge's words, that it "would equally disqualify each discipline in the interdisciplinary critique Harris praises" (`pair__icm_harris__plain__opus56__VS__engine__opus56`). Engine Opus gave a section to a table of C1–C8 and missed it.

4. **The engine added close catches and comparison across works.** On Deutschmann it won for two of three models, and both winners' best insight was one changed sentence inside near-identical passages. I confirmed it in the sources: 49 sentences recur verbatim between the two 2001 articles, and that one does not.

5. **The engine's checklist lead was earned on the texts its prompt was patched for, and the patches do not stop the errors.** The checklist comes from the September memos that also produced the prompt patches (`REDESIGN_ideas_TWEAKS_2026-09-05.md`, the "one lecture" case). Engine Fable still made that claim (Z1 fail, both graders). The engine asks "by what device — a label…"; three engine readings then made four false "dismissed by label" claims, and no plain reading made one (`P/grades/check__*__engine__fable52__*`, `check__cop_zambrana__engine__opus56__*`). Flagged errors in both arms fall into four classes: reported speech taken as the author's, a dropped qualifier, "only/entirely", and "new in 2022" for something in the 2001 texts. The critic rules on ledger rows, so "rejected or weakened claims can therefore remain in prose" (`STUDY_ideas_SYNTHESIS_2026-09-05.md`).

6. **Run-to-run variation is as large as the arm effect.** The heading/body conflict in Harris's argument three was found by plain Opus and engine Fable and missed by the other two.

## 2. Design

**An engine definition contains** a question, about ten moves, and extra moves for several works. All engines share three blocks: finding, writing, checking. Cautions go in the checking block, applied claim by claim, and not in the reader's prompt.

**Delete:** dimensions, id prefixes, answer shapes, row quotas, indicator lists (two still quote the September design paper, `conditions_of_possibility_analyzer.yaml:243-244`), method cards naming theorists, the fixed section order, the position map, the text-only rule for genealogy, the ledger and [F] markers written inside the reading, the ledger-only critic, depth sequences, routing tiers, and the phases of `intellectual_genealogy.json`.

**The run.** M is the model under test, at high effort.

| Step | Receives | Returns | Model |
|---|---|---|---|
| 0. Prepare (code) | texts | numbered paragraphs; for several works, repeated passages aligned, differences marked | none |
| 1. Read | source, question, moves ("use the ones that pay on this text"), writing block | a draft reading with its own thesis; no ledger | M |
| 2. Sweep, parallel with 1 | source, moves ("run every one; write no reading") | per move, up to three cards (claim, two quotes, why it matters, the text's best reply) or "nothing" | M |
| 3. Check | source, draft, cards, checking block | per claim: stands, narrow to "…", or drop, with the passage | M in a fresh context for tests; another model family in production |
| 4. Write | all of the above | final reading, then a findings list (finding, quotes, basis, check result, origin); code confirms the quotes and assembles the ledger | M |

Write is told: keep the draft's line unless a checked finding shows the text's weight lies elsewhere; add a sweep finding only if it passes the finding test; use the narrowed wording or answer the passage.

## 3. Method content

### Shared blocks

**What counts as a finding.** A finding is a claim about this text that (a) a careful reader would not have after one reading, (b) rests on two quoted places in the text, or one place plus knowledge you mark "from memory", and (c) changes what a reader should accept or look for. Restating what the text says, cites or contains is not a finding. An absence is a finding only when the text's own standards call for the missing thing.

**Writing.** Open with the most consequential finding as a thesis about this text. Order sections by your argument and head them in the text's terms. Show each finding: quote both places, state the inference, give the text's best reply and say whether it holds. No codes, no inventory, no table that repeats prose. Close with the thesis a reader may keep and the one thing to test first. 1,500–2,200 words.

**Checking.** For every claim beyond restatement, find each quoted span and read its whole sentence and the paragraphs either side.
1. Speaker: the author's assertion, a report of another's view, or a block quotation?
2. Whole sentence: does it run on into a qualifier, parenthesis or condition the claim ignores?
3. Scope: for only, entirely, never, first, unargued, by label, search the whole source for the counter-instance and quote it.
4. Relation: for a contradiction, do both sides share owner, object and condition? If the text has a reconciliation open to it, the finding is a tension or a missing distinction.
5. Dependence: if a conclusion is said to fall with a premise, is there another route to it?
6. Force: is what the reader "must" accept required, recommended or offered?
7. Sequence (several works): for new, dropped or later, quote the other work where it appears.
8. Memory: do you independently recall a claim from outside the text, and how surely?

Delete nothing; the writer decides with your passage in view.

### Genealogy

**Question.** What did this text have to take over, and what did it have to change, to say what it says? What can no longer be asked once its frame is accepted? Use what you know of the traditions it draws on. Mark it "from memory" and attach it to a sentence of the text that it explains.

1. **The operation.** Find the one conversion the text performs on what it inherits: a word made to mean something new, or a question moved into another register. Give the sentence where it happens and what the term or question was before. The conversion most conclusions need is your spine.
2. **The joining words.** Where traditions are joined, list the words they seem to share. Does each mean the same by them? Where the join holds only by the shared word, say what argument is missing.
3. **The source against its user.** For each author or concept leaned on: what was it built to analyse, and what did not make the journey here? What does the author say elsewhere that resists this use? Which period supplies the charge and which the reply?
4. **The nearest unnamed.** Who made this move earlier and is not cited? Whom does the text oppose who already grants much of its point? Claim affinity, never borrowing.
5. **The old grammar.** Read metaphors, connectives and stock phrases for the vocabulary of the position the text says it has left. Quote the denial and the relapse together.
6. **Quotation as evidence.** For each quotation carrying a strong claim: what does the passage establish at most, read alone? Give the narrower claim it supports.
7. **Notes and deferrals.** Read every note, "cf.", "I leave aside", "elsewhere". Which holds an objection, rival or history that would change the argument if moved into the body?
8. **Method on its own instruments.** Apply the text's stated method to its own key categories. Does it meet its own demand?
9. **What can no longer be asked.** Quote what the frame makes sayable. Then name what it closes: who never appears as the subject of a verb, which distinction its sources need that it cannot draw.
10. **Subtraction.** Remove the inherited frame. Which claims keep independent support, and what thesis survives?

### Logic

**Question.** If I accept this text, what exactly have I accepted, and how much of it has the text earned? Work from the text. Use outside knowledge only to state a known distinction or objection, marked.

1. **The real dispute.** Name the opponent addressed and list what, by the text's own report, that opponent already grants. Subtract it. What proposition remains in dispute, and which arguments bear on it?
2. **One claim, several strengths.** Follow each main claim through abstract, heading, body, note and conclusion. Set its strongest and weakest wording side by side. Which do the premises support?
3. **The missing premise, generalised and returned.** Where a step does not follow, write the premise it needs as a general principle. Would the text accept that principle applied to its own preferred position, examples and concessions?
4. **The double-sense term.** For each key inference, find the term carrying it and give two senses: the one that makes the premise true and the one that makes the conclusion follow. Which has the text shown?
5. **Arguments against each other.** Take the arguments in pairs. Do they have the same target, in the same version? Does one assert what another denies, or presuppose what another must establish? If one is called sufficient, what are the rest for? Count the independent lines.
6. **Examples reread.** Take each example apart from its use and state everything it shows. Does it also show what the text denies?
7. **The same test both ways.** List each standard applied to the opponent and apply it to what the text recommends. Where it runs one way only, give the best reason the text could offer.
8. **Both branches.** Take the premise most depends on. If true, is the rest needed? If false, which arguments still reach the conclusion, by what route, and which hit nothing?
9. **The earned conclusion.** Write in one sentence the strongest thesis the arguments support as they stand. Then give the one further premise that would carry it to the stated thesis, and where the text comes closest to supplying it.

## 4. Several works by one author

The unit becomes what is carried between works. Added moves:

1. **Carriers.** Choose six to ten: key terms, a recurring schema, each authority, the question being answered. Quote each one's use in every work and say what moved: its referent, its role (margin or centre), its sign (target or foundation), or who is credited with it.
2. **Twin passages.** Where works repeat a passage, the changed sentence is the finding. Use the aligned passages supplied.
3. **What dropped out.** Name what the later work no longer has, and what now does its job.
4. **Late limits.** Find where a later note or aside restricts an earlier general claim.
5. **Before "new" or "abandoned".** Search the other works and quote what you find. Publication date is not date of formulation; same-year works have no order.

The run adds the alignment in step 0 and check rule 7, and the reading is organised by carrier. When the works exceed one context, one call per work fills a sheet of located quotes per carrier, and Read and Sweep work from the sheets plus the full text of the works that matter most.

## 5. How it could fail, and the test

- The moves come from three article-length texts. On a treatise with one long argument several will return nothing, and Sweep may manufacture tensions as the "device" question did.
- Write may flatten the draft into a list. Judge each final against its own draft; if it does not win, steps 2–4 are not earning.
- A confident false recollection costs more than it earns, and a same-model Check shares the memory. Which model checks best is open: the pilot's two graders differ fourfold on Opus's errors (9 against 2).
- The diagnosis rests on nine pairs, one judge and mostly "slight" margins (15 of 18).

**Comparison.** Held-out texts, each model, two runs per cell, both orders, findings list removed from every arm. Four arms:

- P1: one plain call, the baseline.
- P4: two plain readings, then the same Check and Write, with no method text.
- M1: one call with the question, moves and writing block.
- M4: the full run.

M4 against P4 measures the method at equal calls. P4 against P1 measures calls alone. M1 against P1 measures method alone. If M4 ≈ P4 > P1, keep the run and drop the moves. The origin tag on each finding shows which moves produced what the judge credits; a move that never does is deleted.
