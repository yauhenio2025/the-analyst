"""The reading shape: draft, independent second reader, a check that rules, revision (study 2026-12-22)."""
import importlib.util
from pathlib import Path

import pytest
import yaml

from src.engines.registry import get_engine_registry
from src.executor import engine_runner, output_budget
from src.executor.reading_runner import run_reading
from src.operationalizations.registry import get_operationalization_registry
from src.stages import reading_composer as rc

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "communications/study/reading_engines_2026_12_22"
ENGINES = {"genealogical_reading": "genealogy", "logical_reading": "logic"}
ONE = {"essay": "Critique needs a standard. The author says no standard is available to anyone at all. Yet the last section judges the present by one."}
TWO = {"early": "Ideology is the culture of an alienated society, and critique must confront it with life. Marx is quoted here with evident approval throughout the whole essay. The cure is a new culture that speaks to real life directly.",
       "late": "Ideology is the culture of an alienated society, and critique must confront it with life. Marx is quoted here with two objections throughout the whole essay. The cure is a new culture that speaks to real life directly."}


def _as_studied(text):
    """The check without the one line added after the study."""
    added = [x for x in text.splitlines(True) if x.startswith("- Left undone:")]
    assert len(added) == 1
    return text.replace(added[0], "")


def _records(key):
    return get_engine_registry().get_capability_definition(key), get_operationalization_registry().get(key)


@pytest.mark.parametrize("key,study", ENGINES.items())
def test_the_engine_records_are_the_ones_that_were_tested(key, study):
    cap, op = _records(key)
    assert cap is not None and {d: op.mode_for_depth(d) for d in ("surface", "standard", "deep")} == {"surface": "draft", "standard": "second_reader", "deep": "second_reader"}
    frozen, shared = yaml.safe_load((STUDY / f"{study}.yaml").read_text()), yaml.safe_load((STUDY / "shared.yaml").read_text())
    r = op.process.reading
    assert r.question == frozen["question"] and r.task == shared["plain_task"][study]
    for mine, theirs in ((r.moves, frozen["moves"]), (r.corpus_moves, frozen["corpus_moves"])):
        assert [(m.key.replace("_", " "), m.do, m.beware) for m in mine] == [(m["key"], m["do"], m["beware"]) for m in theirs]
    assert all(rc.blocks()[k] == shared[k] for k in ("writing", "finding", "cards", "revise")) and _as_studied(rc.blocks()["check"]) == shared["check"]


@pytest.mark.parametrize("key,study", ENGINES.items())
@pytest.mark.parametrize("documents", [ONE, TWO], ids=["one text", "several works"])
def test_the_service_sends_the_prompts_that_were_tested(key, study, documents, tmp_path, monkeypatch):
    pytest.importorskip("anthropic")
    spec = importlib.util.spec_from_file_location("reading_study", ROOT / "scripts/study_reading_engines_2026_12_22.py")
    s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
    paths = {}
    for k, t in documents.items():
        paths[k] = tmp_path / f"{k}.txt"; paths[k].write_text(t, encoding="utf-8")
    sent = {}

    def fake(path, model, system, source, ask, effort="high", cache=False):
        text = {"2_second_reader": "CARDS", "3_check": "RULINGS"}.get(path.stem, "DRAFT" if path.parent.name == "plain1" else "FINAL")
        path.write_text(text, encoding="utf-8"); sent[(path.parent.name, path.stem)] = (model, system, f"{source}\n\n{ask}"); return text
    monkeypatch.setattr(s, "CASES", {"t": (study, False, paths)}); monkeypatch.setattr(s, "OUT", tmp_path / "out"); monkeypatch.setattr(s, "call", fake)
    s.run_arm("t", "plain1", "r"); s.run_arm("t", "engine4", "r")
    r = _records(key)[1].process.reading
    mine = {("plain1", "final"): ("draft", rc.draft_prompt(key, r, documents)), ("engine4", "2_second_reader"): ("second_reader", rc.second_reader_prompt(key, r, documents)),
            ("engine4", "3_check"): ("check", rc.check_prompt(key, documents, "DRAFT", "CARDS")), ("engine4", "final"): ("revise", rc.revise_prompt(key, r, documents, "DRAFT", "CARDS", "RULINGS"))}
    assert set(mine) == set(sent)
    for step, (role, p) in mine.items():
        assert (r.models[role], p.system, _as_studied(p.user) if role == "check" else p.user) == sent[step], step


PLAIN = ("conceptual_reading", "dialectical_reading", "evidential_reading")


@pytest.mark.parametrize("key", PLAIN)
@pytest.mark.parametrize("documents", [ONE, TWO], ids=["one text", "several works"])
def test_an_engine_without_moves_sends_the_studys_plain_second_reader(key, documents):
    cap, op = _records(key); r = op.process.reading
    shared = yaml.safe_load((STUDY / "shared.yaml").read_text())
    p = rc.second_reader_prompt(key, r, documents)
    assert cap is not None and not r.moves and op.mode_for_depth("standard") == "second_reader" and op.mode_for_depth("surface") == "draft"
    assert p.user == (f"{rc.source_text(documents)}\n\nRead the whole source closely and return what is most worth saying about it. "
                      f"Keep at most 14 findings, the best you have.\n\n{shared['finding']}\n\n{shared['cards']}")
    assert p.system == rc.draft_prompt(key, r, documents).system and "{" not in p.system


def _fake_calls(answers, seen):
    def call(system, user, *, model_hint, label, **kw):
        step = label.split(" | ")[-1]; seen.append((step, model_hint, output_budget.current_effort(), user))
        if isinstance(answers[step], Exception): raise answers[step]
        return {"content": answers[step], "model_used": model_hint, "input_tokens": 10, "output_tokens": 5}
    return call


ANSWERS = {"draft": "THE DRAFT", "second_reader": "THE CARDS", "check": "THE RULINGS", "revise": "# Essay\n\nThe standard returns.",
           "findings_list": '## Findings ledger\n- [F1] A standard is denied and then used — dim: finding — anchor: "Yet the last section judges the present by one." — confidence: high\n- [F2] Invented — dim: finding — anchor: "words that are nowhere in the essay" — confidence: high'}


def test_a_full_run_keeps_the_essay_clean_and_only_verified_rows():
    cap, op = _records("logical_reading"); seen, saved = [], []
    out = run_reading(cap, op.process, ONE, call_fn=_fake_calls(ANSWERS, seen), on_call=saved.append)
    by = {s[0]: s for s in seen}
    assert set(by) == set(ANSWERS) and [c.step_key for c in saved] == ["draft", "second_reader", "check", "revise", "findings_list"]
    assert "THE DRAFT" not in by["second_reader"][3] and "THE CARDS" not in by["draft"][3]
    assert by["second_reader"][1] == "claude-fable-5-2" and by["draft"][1] == by["check"][1] == by["revise"][1] == "claude-opus-5-6"
    assert all(by[s][2] == "high" for s in ("draft", "second_reader", "check", "revise")) and output_budget.current_effort() is None
    essay, ledger = out.final_content.split("## Findings ledger")
    assert essay.strip() == ANSWERS["revise"] and "[F1]" in ledger and "Invented" not in ledger and out.final_wall["dropped_unverified"] == ["F2"]


def test_the_reading_survives_a_failed_findings_list_and_a_failed_reader_stops_the_run():
    cap, op = _records("genealogical_reading"); saved = []
    out = run_reading(cap, op.process, ONE, call_fn=_fake_calls({**ANSWERS, "findings_list": RuntimeError("down")}, []))
    assert out.final_content == ANSWERS["revise"] and "down" in out.final_wall["findings_list_error"]
    with pytest.raises(RuntimeError, match="refused"):
        run_reading(cap, op.process, ONE, call_fn=_fake_calls({**ANSWERS, "second_reader": RuntimeError("refused")}, []), on_call=saved.append)
    assert [c.step_key for c in saved] == ["draft"]
    with pytest.raises(RuntimeError, match="returned no text"):
        run_reading(cap, op.process, ONE, call_fn=_fake_calls({**ANSWERS, "check": " "}, []))


def test_shared_passages_finds_the_changed_sentence_and_nothing_in_unrelated_works():
    found = rc.shared_passages(TWO)
    assert found.count("- CHANGED") == 1 and "evident approval" in found and "two objections" in found and "(2 further sentences" in found
    assert rc.shared_passages({"a": ONE["essay"], "b": TWO["early"]}) == ""


def test_a_method_effort_is_kept_on_long_inputs_and_other_calls_are_unchanged(monkeypatch):
    used = []

    class Backend:
        def _r(self, how, kw):
            used.append((how, kw["thinking_effort"]))
            return type("R", (), dict(content="x", model_id="claude-opus-5-6", input_tokens=1, output_tokens=1, thinking_tokens=0, duration_ms=1, partial=False, stop_reason="end_turn"))()
        def execute_sync(self, **kw): return self._r("sync", kw)
        def execute_streaming(self, **kw): return self._r("stream", kw)
    monkeypatch.setattr(engine_runner, "get_backend", lambda m: Backend()); monkeypatch.setattr(engine_runner, "PREFER_SYNC", True)
    long = "word " * 90_000
    engine_runner.run_engine_call("s", long, model_hint="claude-opus-5-6")
    with output_budget.effort("high"):
        engine_runner.run_engine_call("s", long, model_hint="claude-opus-5-6")
    assert used == [("sync", None), ("stream", "high")]


def test_the_light_route_serves_the_draft_and_refuses_the_long_run():
    from src.dossier.engine_call import call_engine
    from src.sources.schemas import SourceSpec
    src = [SourceSpec(kind="paste", key="essay", title="Essay", text=ONE["essay"])]
    with pytest.raises(ValueError, match="dossier job"):
        call_engine("logical_reading", src, depth="standard", spend_cap_usd=5)
    seen = []
    out = call_engine("logical_reading", src, spend_cap_usd=5, call_fn=_fake_calls(ANSWERS, seen))
    assert out["final_output"] == "THE DRAFT" and [s[0] for s in seen] == ["draft"] and out["model"] == "claude-opus-5-6"


def test_the_engines_are_offered_with_the_cost_the_study_measured():
    from src.dossier.catalog import purpose_catalog
    c = purpose_catalog("analyst", corpus_chars=61_000, n_docs=1)
    offered = {e["engine_key"]: e for g in c["groups"] for e in g["engines"]}
    for key in (*ENGINES, *PLAIN):
        d = offered[key]["depths"]
        assert 0.2 < d["surface"]["est_cost_usd"] < 0.6 and 2.2 < d["standard"]["est_cost_usd"] < 3.5 and d["standard"]["est_minutes"] > 10
        assert next(r for r in c["recipes"] if r["key"] == key)["est_cost_usd"] > 2.2
    assert offered["argument_architecture"]["depths"]["surface"]["est_cost_usd"] < 0.6


@pytest.mark.parametrize("effort,survives", [("high", True), (None, False)])
def test_a_long_silent_think_is_not_taken_for_a_stall(monkeypatch, effort, survives):
    """The first real run died here: Fable thought for more than 120 s, and the answer was thrown away as it arrived."""
    pytest.importorskip("anthropic")
    import anthropic
    from src.llm import backends
    now = [0.0]
    monkeypatch.setattr(backends.time, "time", lambda: now[0])
    ev = type("E", (), dict(type="content_block_delta", delta=type("D", (), dict(type="text_delta", text="The answer."))()))()
    final = type("M", (), dict(stop_reason="end_turn", content=[type("B", (), dict(text="The answer."))()], usage=type("U", (), dict(input_tokens=1, output_tokens=2))()))()

    class Stream:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def __iter__(self):
            yield type("E", (), dict(type="message_start"))()
            now[0] = 300.0
            yield ev
        def get_final_message(self): return final
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: type("C", (), dict(messages=type("S", (), dict(stream=lambda self, **k: Stream()))()))())
    run = lambda: backends.AnthropicBackend("claude-fable-5-2").execute_streaming("s", "u", max_tokens=100, thinking_effort=effort, label="t")
    if survives:
        assert run().content == "The answer."
    else:
        with pytest.raises(TimeoutError, match="stalled"):
            run()


@pytest.mark.parametrize("depth,steps", [("surface", ["draft"]), ("standard", ["draft", "second_reader", "check", "revise", "findings_list", "reading"])])
def test_a_dossier_job_saves_every_call_and_the_reading_last(monkeypatch, depth, steps):
    from src.executor import chain_runner as cr, reading_runner as rr
    from src.executor.context_broker import split_ledger
    from src.executor.ledger_walls import parse_rows
    cap, _ = _records("genealogical_reading"); seen, saved, counted = [], [], []
    monkeypatch.setattr(rr, "_default_call", _fake_calls(ANSWERS, seen))
    monkeypatch.setattr(cr, "save_output", lambda **kw: saved.append(kw))
    monkeypatch.setattr(cr, "update_job_tokens", lambda *a, **kw: counted.append(kw))
    out = cr._run_engine_passes(cap_def=cap, focus_dimensions=None, document_text="", depth=depth, previous_engine_output=None, upstream_context="WHAT THE READER ASKED",
                                    context_emphasis=None, engine_label=None, job_id="offline", phase_number=1.0, work_key="", model_hint="sonnet",
                                    requires_full_documents=False, cancellation_check=None, documents=ONE)
    assert [s["stance_key"] for s in saved] == steps and [s["pass_number"] for s in saved] == list(range(1, len(steps) + 1))
    assert len(counted) == len(seen) == min(len(steps), 5) and out[-1].content == saved[-1]["content"]
    assert all("sonnet" not in s[1] for s in seen if s[0] != "findings_list")   # the dossier's blanket hint does not replace the tested models
    assert "WHAT THE READER ASKED" in seen[0][3]
    if depth == "standard":
        prose, ledger = split_ledger(saved[-1]["content"])
        assert prose == ANSWERS["revise"] and [r.id for r in parse_rows(ledger)] == ["F1"] and saved[-1]["role"] == "synthesis"
        assert {s["stance_key"]: s["role"] for s in saved}["check"] == "verification"
