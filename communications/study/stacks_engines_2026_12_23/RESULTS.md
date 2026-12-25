# The reading engines on the user's own material (23 December 2026)

Subscriptions only: Opus 5.6 on geekom-mini's Claude login, Astra 6.3 on the Mac Studio's Codex login. Data (local): `data/study/stacks_engines_2026_12_23/`. Scripts: `scripts/study_stacks_engines_*_2026_12_23.py`.

## 1. Varoufakis: where *Technofeudalism* comes from
Ten earlier books read in full (575 passages, 209 kept), then `genealogical_reading`. Against one request to Opus with five of the earlier books in full, the engine's memo won 4 of 4 blind comparisons (Opus and Astra, both orders), "clear" each time. All 94 cited quotations are on the page cited. The control lacked the 1998 textbook, a main source of the memo's findings, so part of the lead is coverage. The judges are the models that wrote the memo.

## 2. A Stacks pillar: Márkus on planning
Main findings (12 per final memo) judged blind by both models. Passing means: true, not already in the pillar, and enough to change a proposition, for both.

| Reading | Passed |
|---|---|
| logical | 7 of 12 |
| plain prompt | 4 of 12 |
| genealogical | 3 of 12 |
| dialectical | 3 of 12 |

## 3. Feeding findings into Stacks' own `revise`
Two rounds on a local copy, 18 proposition tests each: one ordinary, one with 13 engine findings added. Whole pages compared blind: Opus preferred the ordinary round twice, Astra the engine round twice, always "slight". No gain shown.

Why, by the judges' own account: the engine round has better distinctions (P7, P5, claims inflated under democratic planning), but the interpreter's criticisms then run through propositions meant to state Márkus's view.

## Decision
- Engine findings do **not** go into `revise`.
- The logical reading should stand beside a finished pillar as a separate critical reading. The other two engines are not worth running on every pillar.
- Built 25 December: `scripts/pillar_critique.py read <slug>` then `deliver <slug>` here; `app/critique.py` and `app/static/theory_critique.html` in Stacks show it at `/theories/<slug>/critique`, linked from the pillar's header where a critique exists. It writes only `critique.json` in the lane. To undo: delete that file, or remove the two lines naming `critique` in Stacks' `app/main.py` and the one in `_links` of `app/theories.py`.

Twelve pillars read on 25 December (Márkus 5, Ilyenkov 3, Ihde, Hubig, Ropohl, Echeverría). Claude's weekly allowance went from 80 to 83 per cent. 20 claimed errors in the pillars, 16 kept: four failed the check that the pillar's words and the text's words really contradict each other.

## Errors found in the live pillar (v7)
- P17 says the passages give no estimate of how much prices and housing widen inequality. They do: white-collar families receive on average 50 per cent more price subsidy, and new living space costs the highest-income families about one-third less (*Dictatorship over Needs*, PDF p. 49; both quotations are in the lane's `findings.json`). Both revised copies repeat the error.
- P1 reads "control over the direction and character of employment" (1982) as jobs. The 1983 text has "its employment", meaning the use of the surplus.

## Limits
One pillar, one author, two model judges, one run of each arm.
