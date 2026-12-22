"""Run an engine of the reading shape (study 2026-12-22, communications/study/reading_engines_2026_12_22/RESULTS.md).

`draft`: one free reading. `second_reader`: the draft and an independent second reader side by side, a check that rules on
both with the passage in view, a revision that is the product, then a list of its findings with quotes that code verifies.
The essay carries no ids; the list follows it under the usual heading so the readings ledger and the desks can use the rows.
"""
from __future__ import annotations

import contextvars
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Optional

from src.executor.ledger_walls import SourceIndex, parse_rows, render_rows, verify_rows
from src.executor.output_budget import effort
from src.executor.process_runner import CallFn, ProcessRunResult, StepCall, _default_call, _invoke, _ledger_text, _recorder
from src.operationalizations.schemas import ProcessSpec
from src.stages import reading_composer as rc

logger = logging.getLogger(__name__)

# What each call used, mean of the 13 runs of version 2 in the study: (tokens beside the source, tokens written with thinking, seconds).
MEASURED = {"draft": (400, 13_000, 114), "second_reader": (1_500, 28_000, 276), "check": (8_500, 38_500, 296), "revise": (14_000, 10_300, 86),
            "findings_list": (5_000, 3_000, 40)}


def estimate_reading(spec: ProcessSpec, corpus_chars: int, mode: str) -> tuple[float, float]:
    """(cost_usd, minutes) of one run from what the study's runs used; the first two calls run side by side."""
    from src.events.pricing import estimate_cost
    roles = ["draft"] if mode == "draft" else list(MEASURED)
    usd = sum(estimate_cost(spec.reading.models[r], corpus_chars // 4 + MEASURED[r][0], MEASURED[r][1]) or 0.0 for r in roles)
    seconds = sum(MEASURED[r][2] for r in roles) - (MEASURED["draft"][2] if mode != "draft" else 0)
    return round(usd, 2), round(seconds / 60, 1)


def run_reading(cap_def: Any, spec: ProcessSpec, documents: dict[str, str], *, mode: str = "second_reader", depth: str = "standard",
                model: Optional[str] = None, call_fn: Optional[CallFn] = None, cancellation_check: Optional[Callable[[], bool]] = None,
                on_call: Optional[Callable[[StepCall], None]] = None, upstream_context: str = "") -> ProcessRunResult:
    """`model` replaces the writer's model (draft, check, revision) when a caller names one; the second reader stays the record's."""
    if spec.reading is None:
        raise ValueError(f"{cap_def.engine_key}: mode {mode!r} needs process.reading in its operationalization")
    if mode not in ("draft", "second_reader"):
        raise ValueError(f"unknown reading mode {mode!r}")
    reading, key, t0 = spec.reading, cap_def.engine_key, time.time()
    result = ProcessRunResult(engine_key=key, process_key=spec.key)
    record = _recorder(result, on_call)
    call_fn = call_fn or _default_call
    big = sum(len(v) for v in documents.values()) > 600_000

    def ask(prompt, *, at: str = reading.effort) -> StepCall:
        chosen = model if model and prompt.step_key in ("draft", "check", "revise") else reading.models[prompt.step_key]
        with effort(at):
            sc = _invoke(call_fn, prompt, chosen, depth=depth, big=big, cancellation_check=cancellation_check)
        if not sc.content.strip():
            raise RuntimeError(f"{prompt.label}: the model returned no text ({sc.stop_reason or sc.invocation_error or 'no reason given'})")
        return sc

    first = rc.draft_prompt(key, reading, documents, upstream_context)
    if mode == "draft":
        draft = ask(first)
        record(draft)
        result.final_content, result.final_model, result.seconds = draft.content, draft.model_used, time.time() - t0
        return result

    # Neither reader sees the other's work: the second one is there to look elsewhere.
    prompts = [first, rc.second_reader_prompt(key, reading, documents, upstream_context)]
    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(contextvars.copy_context().run, ask, p) for p in prompts]
        errors, done = [], []
        for f in futures:
            try:
                done.append(f.result())
                record(done[-1])   # a paid call is kept even when its neighbour fails
            except BaseException as exc:
                errors.append(exc)
    if errors:
        raise errors[0]
    draft, second = done
    ruled = ask(rc.check_prompt(key, documents, draft.content, second.content))
    record(ruled)
    final = ask(rc.revise_prompt(key, reading, documents, draft.content, second.content, ruled.content, upstream_context))
    record(final)
    result.final_content, result.final_model = final.content.strip(), final.model_used

    try:   # the list serves the ledger; losing it must not lose the reading
        listed = ask(rc.findings_list_prompt(key, documents, result.final_content), at="low")
        rows = parse_rows(_ledger_text(listed.content))
        report = verify_rows(rows, SourceIndex(documents))
        kept = [r for r in rows if r.anchor_verified]
        listed.wall = {**report.as_dict(), "listed": len(rows), "dropped_unverified": [r.id for r in rows if not r.anchor_verified]}
        record(listed)
        result.final_wall = listed.wall
        if kept:
            result.final_content += "\n\n" + render_rows(kept)
    except InterruptedError:
        raise
    except Exception as exc:
        logger.exception("%s: the findings list failed; the reading is kept without it", key)
        result.final_wall = {"findings_list_error": f"{type(exc).__name__}: {exc}"[:300]}
    result.seconds = time.time() - t0
    return result
