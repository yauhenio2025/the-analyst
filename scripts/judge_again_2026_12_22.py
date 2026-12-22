"""A further judge for the frozen study (PLAN.md, Amendment 4): same prompt, same readings, a model reached through OpenRouter.

  python scripts/judge_again_2026_12_22.py --model google/gemini-4-neon --name neon4 --stop-at 6.5

Verdicts and receipts land beside the earlier judges', so `study_reading_engines_2026_12_22.py --round held1 --report` shows them too.
A finished judgement is never repeated. No call starts once this judge's receipts reach --stop-at dollars.
"""
from __future__ import annotations
import argparse, importlib.util, json, pathlib, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

spec = importlib.util.spec_from_file_location('study', pathlib.Path(__file__).with_name('study_reading_engines_2026_12_22.py'))
study = importlib.util.module_from_spec(spec); spec.loader.exec_module(study)
HELD = ['chen', 'elling', 'hegelconcept', 'castoriadis', 'markus']
PAIRS = [('held1', 'engine4', 'plain1'), ('held2', 'engine4', 'plain1'), ('held1', 'engine4', 'plain4')]     # in order of what matters most
lock = threading.Lock()


def spent(name: str) -> float:
    return sum(json.loads(p.read_text()).get('cost_usd') or 0 for p in study.OUT.rglob(f'judged/receipts/*__{name}.json'))


def ask(model: str, name: str, stop_at: float, rnd: str, case: str, a: str, b: str) -> None:
    d = study.OUT / rnd / case / 'judged'; path = d / f'{a}__{b}__{name}.json'
    if path.exists() and path.stat().st_size > 200: return
    with lock:
        if spent(name) >= stop_at: print('not started, stop reached:', rnd, case, a, b, flush=True); return
    ra, rb = ((study.OUT / rnd / case / z / 'final.md').read_text(encoding='utf-8') for z in (a, b))
    user = f'{study.sources(case)}\n\nREADING A\n\n{ra}\n\n=====\n\nREADING B\n\n{rb}\n\n=====\n\nCompare them.'
    body = {'model': model, 'max_tokens': 64000, 'reasoning': {'effort': 'high'}, 'usage': {'include': True}, 'messages': [{'role': 'system', 'content': study.JUDGE}, {'role': 'user', 'content': user}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(), headers={'authorization': 'Bearer ' + study.load_key('OPENROUTER_API_KEY'), 'content-type': 'application/json'})
    t0 = time.time()
    for attempt in range(3):
        try: r = json.loads(urllib.request.urlopen(req, timeout=1200).read()); break
        except urllib.error.HTTPError as ex:
            if ex.code not in (429, 500, 502, 503) or attempt == 2: raise RuntimeError(f'OpenRouter {ex.code}: {ex.read()[:300]!r}')
            time.sleep(20 * (attempt + 1))
    if 'choices' not in r: raise RuntimeError(f'OpenRouter: {json.dumps(r)[:300]}')
    c, u = r['choices'][0], r['usage']; text = c['message'].get('content') or ''
    rec = {'step': path.stem, 'model': model, 'served': r.get('model'), 'provider': r.get('provider'), 'effort': 'high', 'system': study.JUDGE, 'ask': user[-len(ra) - len(rb) - 80:], 'stop_reason': c.get('finish_reason'),
           'input_tokens': u['prompt_tokens'], 'output_tokens': u['completion_tokens'], 'cost_usd': round(u.get('cost') or 0, 4), 'seconds': round(time.time() - t0, 1), 'answer': text}
    (d / 'receipts').mkdir(exist_ok=True); (d / 'receipts' / f'{path.stem}.json').write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding='utf-8')
    if not text or c.get('finish_reason') != 'stop': raise RuntimeError(f'{path.name}: no usable answer ({c.get("finish_reason")})')
    path.write_text(text, encoding='utf-8'); print(time.strftime('%H:%M:%S'), rnd, case, path.stem, f"{rec['input_tokens']}+{rec['output_tokens']}", f"{rec['seconds']:.0f}s", f"${rec['cost_usd']:.3f}", flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--model', required=True); p.add_argument('--name', required=True); p.add_argument('--stop-at', type=float, required=True); a = p.parse_args()
    jobs = [(a.model, a.name, a.stop_at, rnd, case, *order) for rnd, x, y in PAIRS for case in HELD for order in ((x, y), (y, x))]
    def safe(j):
        try: ask(*j)
        except Exception as ex: print('FAILED', j[3:], repr(ex)[:400], flush=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(safe, jobs))
    print(f'{a.name}: ${spent(a.name):.2f}; study receipts in all ${study.spent():.2f}')
    for rnd in ('held1', 'held2'): print('==', rnd); study.report(rnd)
