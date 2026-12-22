"""Run the service's own reading engines on the Claude login instead of a paid key, to try a change before it is deployed.

  python scripts/readings_on_subscription.py --recheck markus:held1,markus:held2          # check and revision again over the study's drafts and findings
  python scripts/readings_on_subscription.py --engine conceptual_reading --case elling     # a whole run, then Sonnet 5.6 against its own draft in both orders
  python scripts/readings_on_subscription.py --engine evidential_reading --case riley2003=/path/to/text.txt     # the same on a text outside the study

Prompts come from src/stages/reading_composer.py, so what is tried is what the service sends. Every answer is saved as it arrives and a finished one is
never repeated. A call that would bill a key, or draw on paid overage, stops the script.
"""
from __future__ import annotations
import argparse, importlib.util, json, os, pathlib, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('study', ROOT / 'scripts/study_reading_engines_2026_12_22.py')
study = importlib.util.module_from_spec(spec); spec.loader.exec_module(study)
from src.engines.registry import get_engine_registry
from src.executor.reading_runner import run_reading
from src.operationalizations.registry import get_operationalization_registry
from src.stages import reading_composer as rc

ENV = {k: v for k, v in os.environ.items() if k not in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN')} | {'CLAUDE_CODE_MAX_OUTPUT_TOKENS': '64000'}
EMPTY = tempfile.mkdtemp(); STOP = threading.Event()


def ask(path: pathlib.Path, model: str, system: str, user: str, effort: str = 'high') -> str:
    if path.exists() and path.stat().st_size > 100: return path.read_text(encoding='utf-8')
    if STOP.is_set(): raise RuntimeError('stopped: the subscription window is used up')
    path.parent.mkdir(parents=True, exist_ok=True); t0 = time.time(); text, rec = '', {'model': model, 'effort': effort, 'system': system, 'user': user}
    r = subprocess.run(['claude', '-p', '--model', model, '--effort', effort, '--safe-mode', '--strict-mcp-config', '--tools', '', '--no-session-persistence', '--output-format', 'stream-json', '--verbose', '--system-prompt', system],
                       input=user, capture_output=True, text=True, env=ENV, cwd=EMPTY, timeout=1800)
    for line in r.stdout.splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('subtype') == 'init': rec['key_source'] = e.get('apiKeySource')
        if e.get('type') == 'rate_limit_event':
            rec['limits'] = e['rate_limit_info']
            if e['rate_limit_info'].get('isUsingOverage'): STOP.set()
        if e.get('type') == 'result': text = e.get('result') or ''; rec.update(is_error=e.get('is_error'), stop_reason=e.get('stop_reason'), usage=e.get('usage'), models=list(e.get('modelUsage') or {}))
    if rec.get('key_source') not in (None, 'none'): STOP.set(); raise RuntimeError(f"this call used a key ({rec['key_source']}), not the login")
    rec.update(seconds=round(time.time() - t0), answer=text, stderr=r.stderr[-500:])
    (path.parent / 'receipts').mkdir(exist_ok=True); (path.parent / 'receipts' / f'{path.stem}.json').write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding='utf-8')
    if not text or rec.get('is_error') or rec.get('stop_reason') not in (None, 'end_turn'): raise RuntimeError(f"{path}: no usable answer ({rec.get('stop_reason')}) {text[:200]} {rec['stderr']}")
    path.write_text(text, encoding='utf-8'); lim = rec.get('limits') or {}
    print(time.strftime('%H:%M:%S'), path.relative_to(study.OUT), model, f"{len(text.split())} words {rec['seconds']}s", {k: v for k, v in lim.items() if k in ('status', 'rateLimitType', 'utilization', 'isUsingOverage')}, flush=True)
    return text


def named(case: str) -> str:
    if '=' in case: key, path = case.split('=', 1); study.CASES[key] = ('', False, {key: pathlib.Path(path)}); return key
    return case


def documents(case: str) -> dict[str, str]:
    return {k: p.read_text(encoding='utf-8') for k, p in study.CASES[case][2].items()}


def recheck(case: str, rnd: str) -> None:
    key = {'genealogy': 'genealogical_reading', 'logic': 'logical_reading'}[study.CASES[case][0]]; r = get_operationalization_registry().get(key).process.reading
    docs, old, d = documents(case), study.OUT / rnd / case, study.OUT / 'recheck' / rnd / case
    draft, cards = (old / 'plain1/final.md').read_text(encoding='utf-8'), (old / 'engine4/2_second_reader.md').read_text(encoding='utf-8')
    p = rc.check_prompt(key, docs, draft, cards); ruled = ask(d / '3_check.md', r.models['check'], p.system, p.user)
    p = rc.revise_prompt(key, r, docs, draft, cards, ruled); ask(d / 'final.md', r.models['revise'], p.system, p.user)


def whole(key: str, case: str) -> None:
    d = study.OUT / 'expansion' / key / case; docs = documents(case)
    def call(system, user, *, model_hint, label, **kw):
        step = label.split(' | ')[-1]
        return {'content': ask(d / f'{step}.md', model_hint, system, user, 'low' if step == 'findings_list' else 'high'), 'model_used': model_hint, 'input_tokens': 0, 'output_tokens': 0}
    out = run_reading(get_engine_registry().get_capability_definition(key), get_operationalization_registry().get(key).process, docs, call_fn=call)
    (d / 'service_output.md').write_text(out.final_content, encoding='utf-8'); print(key, case, 'findings list:', out.final_wall, flush=True)
    src = study.sources(case); essay = {s: (d / f'{s}.md').read_text(encoding='utf-8') for s in ('draft', 'revise')}
    def judge(o):
        a, b = o; v = ask(d / f'judged_{a}__{b}.json', study.SONNET, study.JUDGE, f'{src}\n\nREADING A\n\n{essay[a]}\n\n=====\n\nREADING B\n\n{essay[b]}\n\n=====\n\nCompare them.')
        j = json.loads(v[v.index('{'):v.rindex('}') + 1]); print(key, case, 'winner:', {'A': a, 'B': b}.get(j['winner'], 'tie'), j['margin'], '|', j['reason'][:300], flush=True)
    with ThreadPoolExecutor(2) as ex: list(ex.map(judge, [('draft', 'revise'), ('revise', 'draft')]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--recheck', default=''); p.add_argument('--engine'); p.add_argument('--case', default=''); a = p.parse_args()
    jobs = [(recheck, x.split(':')) for x in a.recheck.split(',') if x] + [(whole, (a.engine, named(c))) for c in a.case.split(',') if c]
    def safe(j):
        try: j[0](*j[1])
        except Exception as ex: print('FAILED', j[1], repr(ex)[:500], flush=True)
    with ThreadPoolExecutor(3) as ex: list(ex.map(safe, jobs))
