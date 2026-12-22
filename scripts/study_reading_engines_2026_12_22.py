"""Do rebuilt genealogy and logic engines beat a one-shot prompt? Plan and rules: communications/study/reading_engines_2026_12_22/PLAN.md

  python scripts/study_reading_engines_2026_12_22.py --cases harris,zambrana --arms plain1,plain4,engine4 --round dev1
  python scripts/study_reading_engines_2026_12_22.py --cases harris --round dev1 --judge
  python scripts/study_reading_engines_2026_12_22.py --round dev1 --report

Claude calls bill the project's own API key (hard cap below); Astra runs through the Codex login. Every call leaves a receipt
with its full prompt, answer, tokens, cost and seconds, and a finished call is never repeated.
"""
from __future__ import annotations
import argparse, difflib, hashlib, json, os, pathlib, re, subprocess, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import anthropic, yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = pathlib.Path('/home/evgeny/projects/the-analyst')                     # sources and .env live in the main checkout, untracked
ENG = ROOT / 'communications/study/reading_engines_2026_12_22'
OUT = MAIN / 'data/study/reading_engines_2026_12_22'
IDEAS, MARKUS = MAIN / 'data/study/sources_ideas', pathlib.Path('/home/evgeny/projects/markus/markdown')
CAP_USD = 92.0
PRICE = {'claude-fable-5-2': (8.0, 40.0), 'claude-opus-5-6': (4.0, 20.0), 'claude-sonnet-5-6': (2.0, 10.0), 'gemini-3.1-pro-preview': (2.0, 12.0)}    # USD per million tokens, 22 Dec 2026
GEMINI, FABLE, OPUS, SONNET, ASTRA = 'gemini-3.1-pro-preview', 'claude-fable-5-2', 'claude-opus-5-6', 'claude-sonnet-5-6', 'gpt-6.3-astra'
CASES = {   # case: (engine, held out?, {document key: file})
    'harris': ('logic', False, {'harris2026': IDEAS / 'harris2026_eight_arguments_against_honneth.txt'}),
    'zambrana': ('genealogy', False, {'zambrana2025': IDEAS / 'zambrana2025_philosophy_in_the_severe_style_rose.txt'}),
    'deutschmann': ('genealogy', False, {'deutschmann2001_entrepreneurship': IDEAS / 'deutschmann2001_capitalism_as_religion.md', 'deutschmann2001_promise': IDEAS / 'deutschmann2001_promise_of_absolute_wealth.md', 'deutschmann2022': IDEAS / 'deutschmann2022_interpretation_of_capitalism_as_religion.md'}),
    'chen': ('logic', True, {'chen2025': IDEAS / 'chen2025_progress_without_progress_jaeggi.txt'}),
    'elling': ('logic', True, {'elling2025': IDEAS / 'elling2025_amphibian_habits_hegel_second_nature.txt'}),
    'hegelconcept': ('genealogy', True, {'hegels_concept2026': IDEAS / 'hegels_concept_of_the_concept_2026.txt'}),
    'castoriadis': ('genealogy', True, {p.stem: p for p in sorted(IDEAS.glob('castoriadis*.md'))}),
    'markus': ('genealogy', True, {'markus1981': MARKUS / 'Markus-Ideology_and_Its_Ideologies-Philosophy_Social_Criticism-1981.md', 'markus1983': MARKUS / 'Markus-Concepts_of_Ideology_in_Marx-Canadian_J_Pol_Social_Theory-1983.md', 'markus1987': MARKUS / 'Markus-Ideology_Critique_and_Contradiction-Canadian_J_Pol_Social_Theory-1987.md', 'markus2011': MARKUS / 'Markus-On_Ideology_Critique_Critically-Culture_Science_Society-2011.md'}),
}
SHARED = yaml.safe_load((ENG / 'shared.yaml').read_text())
lock = threading.Lock(); _client = None


def load_key(name: str = 'ANTHROPIC_API_KEY') -> str:
    for line in (MAIN / '.env').read_text().splitlines():
        if line.startswith(name + '='): return line.split('=', 1)[1].strip().strip('"\'')
    raise SystemExit('no project key')


def client():
    global _client
    with lock:
        if _client is None: _client = anthropic.Anthropic(api_key=load_key(), max_retries=4)
    return _client


def spent() -> float:
    return sum(json.loads(p.read_text()).get('cost_usd') or 0 for p in OUT.rglob('receipts/*.json'))


def astra_used() -> float:
    """Share of the weekly ChatGPT allowance used, from the newest Codex session that reports it."""
    for f in sorted(pathlib.Path.home().glob('.codex/sessions/*/*/*/*.jsonl'), key=lambda x: x.stat().st_mtime, reverse=True)[:20]:
        m = re.findall(r'"primary":\{"used_percent":([\d.]+)', f.read_text(encoding='utf-8', errors='replace'))
        if m: return float(m[-1])
    return 100.0


def sources(case: str) -> str:
    return '\n\n'.join(f'<document key="{k}">\n{p.read_text(encoding="utf-8")}\n</document>' for k, p in CASES[case][2].items())


def call(path: pathlib.Path, model: str, system: str, source: str, ask: str, effort: str = 'high', cache: bool = False) -> str:
    """One model call. `path` is the answer file; its receipt sits in receipts/ beside it."""
    if path.exists() and path.stat().st_size > 200: return path.read_text(encoding='utf-8')
    rec_path = path.parent / 'receipts' / (path.stem + '.json'); rec_path.parent.mkdir(parents=True, exist_ok=True); t0 = time.time()
    rec = {'step': path.stem, 'model': model, 'effort': effort, 'system': system, 'ask': ask, 'source_sha256': hashlib.sha256(source.encode()).hexdigest(), 'cost_usd': 0.0}
    if model == ASTRA:
        if astra_used() >= 99: raise RuntimeError('ChatGPT weekly allowance nearly used; further calls would draw on paid credits')
        prompt = f'Do not use any tools or read any files; everything you need is below. Answer with the finished text only.\n\n# INSTRUCTIONS\n{system}\n\n# SOURCE\n{source}\n\n# TASK\n{ask}'
        env = {k: v for k, v in os.environ.items() if not k.endswith('_API_KEY')}; tmp = path.with_suffix('.tmp'); empty = OUT / 'empty'; empty.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-m', model, '-c', f'model_reasoning_effort={effort}', '-o', str(tmp), '-'], input=prompt, capture_output=True, text=True, env=env, cwd=empty, timeout=2400)
        text = tmp.read_text(encoding='utf-8') if tmp.exists() else ''; tmp.unlink(missing_ok=True); rec['stderr_tail'] = r.stderr[-400:]
    elif model == GEMINI:
        if spent() > CAP_USD: raise RuntimeError(f'API cap of ${CAP_USD} reached')
        body = {'systemInstruction': {'parts': [{'text': system}]}, 'contents': [{'role': 'user', 'parts': [{'text': source}, {'text': ask}]}], 'generationConfig': {'thinkingConfig': {'thinkingLevel': 'high'}, 'maxOutputTokens': 64000}}
        req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', data=json.dumps(body).encode(), headers={'x-goog-api-key': load_key('GEMINI_API_KEY'), 'content-type': 'application/json'})
        for attempt in range(4):
            try: r = json.load(urllib.request.urlopen(req, timeout=900)); break
            except urllib.error.HTTPError as ex:
                if ex.code not in (429, 500, 503) or attempt == 3: raise RuntimeError(f'Gemini {ex.code}: {ex.read()[:200]!r}')
                time.sleep(20 * (attempt + 1))
        c = r['candidates'][0]; text = ''.join(x.get('text', '') for x in c['content']['parts'] if not x.get('thought')); u = r['usageMetadata']; pin, pout = PRICE[model]
        rec.update(stop_reason='end_turn' if c.get('finishReason') == 'STOP' else c.get('finishReason'), input_tokens=u['promptTokenCount'], output_tokens=u.get('candidatesTokenCount', 0) + u.get('thoughtsTokenCount', 0), model_version=r.get('modelVersion'))
        rec['cost_usd'] = round((rec['input_tokens'] * pin + rec['output_tokens'] * pout) / 1e6, 4)
    else:
        if spent() > CAP_USD: raise RuntimeError(f'API cap of ${CAP_USD} reached')
        blocks = [{'type': 'text', 'text': source, **({'cache_control': {'type': 'ephemeral'}} if cache else {})}] + [{'type': 'text', 'text': ask}]
        with client().messages.stream(model=model, max_tokens=64000, system=system, thinking={'type': 'adaptive'}, output_config={'effort': effort}, messages=[{'role': 'user', 'content': blocks}]) as s: m = s.get_final_message()
        text = ''.join(b.text for b in m.content if b.type == 'text'); u = m.usage; pin, pout = PRICE[model]
        rec.update(stop_reason=m.stop_reason, input_tokens=u.input_tokens, cache_write=u.cache_creation_input_tokens or 0, cache_read=u.cache_read_input_tokens or 0, output_tokens=u.output_tokens)
        rec['cost_usd'] = round((u.input_tokens * pin + rec['cache_write'] * pin * 1.25 + rec['cache_read'] * pin * 0.1 + u.output_tokens * pout) / 1e6, 4)
    rec.update(seconds=round(time.time() - t0, 1), words=len(text.split()), answer=text); rec_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding='utf-8')
    if not text or rec.get('stop_reason') not in (None, 'end_turn'): raise RuntimeError(f'{path.name}: no usable answer ({rec.get("stop_reason")}) {rec.get("stderr_tail", "")}')
    path.write_text(text, encoding='utf-8'); print(time.strftime('%H:%M:%S'), path.parent.name, path.stem, model, f"{rec['words']} words", f"{rec['seconds']:.0f}s", f"${rec['cost_usd']:.2f}", flush=True)
    return text


def twins(case: str, limit: int = 40) -> str:
    """Passages the works share, found by code: sentence pairs that were changed, and sentences one work has between two shared ones."""
    words = lambda t: re.findall(r"[^\W\d_]+", t.lower()); docs = {}
    for k, p in CASES[case][2].items():
        docs[k] = [x for x in (re.sub(r'\s+', ' ', y).strip() for y in re.split(r'(?<=[.!?])\s+|\n\s*\n', p.read_text(encoding='utf-8'))) if len(words(x)) >= 8]
    keys, changed, gaps, same = list(docs), [], [], 0
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            wb = [words(x) for x in docs[b]]; index: dict = {}
            for j, w in enumerate(wb):
                for g in zip(w, w[1:], w[2:], w[3:]): index.setdefault(g, set()).add(j)
            match = []
            for x in docs[a]:
                w = words(x); hits: dict = {}
                for g in zip(w, w[1:], w[2:], w[3:]):
                    for j in index.get(g, ()): hits[j] = hits.get(j, 0) + 1
                best = max(((difflib.SequenceMatcher(None, w, wb[j], autojunk=False).ratio(), j) for j in sorted(hits, key=hits.get, reverse=True)[:3]), default=(0, -1))
                match.append(best if best[0] >= 0.6 else (0, -1))
            for n, (r, j) in enumerate(match):
                if r:
                    out, new = [' '.join(z) for z in (sorted(set(words(docs[a][n])) - set(wb[j])), sorted(set(wb[j]) - set(words(docs[a][n]))))]
                    if difflib.SequenceMatcher(None, out.replace(' ', ''), new.replace(' ', '')).ratio() > 0.8 or not (out or new): same += 1   # identical, or a scanning error
                    else: changed.append((r, a, docs[a][n], b, docs[b][j]))
                elif 0 < n < len(match) - 1 and match[n - 1][0] and match[n + 1][0]: gaps.append((a, docs[a][n], b))
            back = {j for r, j in match if r}
            gaps += [(b, docs[b][j], a) for j in range(1, len(wb) - 1) if j not in back and j - 1 in back and j + 1 in back]
    if not (changed or gaps): return ''
    rows = [f'- CHANGED\n  {a}: "{x}"\n  {b}: "{y}"' for _, a, x, b, y in sorted(changed)[:limit]] + [f'- ONLY IN {a}, between passages it shares with {b}: "{x}"' for a, x, b in gaps[:limit]]
    return f'Passages these works share, lined up by code ({same} further sentences are the same in two works). Scanning errors may cause some differences.\n' + '\n'.join(rows)


def run_arm(case: str, arm: str, rnd: str) -> None:
    """plain1: one call. engine1: one call with the engine's question and moves. plain4 / engine4: plain1's essay as the draft, a second reader, a check, a revision."""
    eng, _, docs = CASES[case]; multi = len(docs) > 1; src = sources(case); base = OUT / rnd / case; d = base / arm; d.mkdir(parents=True, exist_ok=True)
    task = SHARED['plain_task'][eng].format(what='works by one author' if multi else 'text', dev=', and how it develops across the works' if multi else '')
    writing = SHARED['writing'].format(words='2,300 to 3,000' if multi else '1,800 to 2,500'); e = yaml.safe_load((ENG / f'{eng}.yaml').read_text())
    moves = '\n'.join(f"- **{m['key']}**: {m['do']} Beware of {m['beware']}." for m in e['moves'] + (e['corpus_moves'] if multi else [])); aligned = twins(case) if multi else ''
    if arm == 'plain1': call(d / 'final.md', OPUS, task, src, writing); return
    if arm == 'engine1': call(d / 'final.md', OPUS, f"{task}\n\n{e['question']}", src, f"Ways of looking that find what a first reading misses. Use the ones that pay on this material and ignore the rest; they are not headings.\n{moves}\n\n{aligned}\n\n{writing}"); return
    draft = (base / 'plain1' / 'final.md').read_text(encoding='utf-8')
    if arm == 'engine4': system, ask = f"{task}\n\n{e['question']}", f"Work through every move below on the whole source, one at a time. Look especially for passages far apart that bear on each other. Many moves will find nothing worth keeping: pass over those in silence. Keep at most 14 findings, the best you have.\n\n{moves}\n\n{aligned}\n\n{SHARED['finding']}\n\n{SHARED['cards']}"
    else: system, ask = task, f"Read the whole source closely and return what is most worth saying about it. Keep at most 14 findings, the best you have.\n\n{SHARED['finding']}\n\n{SHARED['cards']}"
    cards = call(d / '2_second_reader.md', FABLE, system, src, ask); pair = f'DRAFT READING\n\n{draft}\n\n=====\n\nSEPARATE FINDINGS\n\n{cards}'
    ruled = call(d / '3_check.md', OPUS, 'You are a demanding scholarly critic. You check claims about texts against the texts.', src, f"{SHARED['check']}\n\n{pair}")
    call(d / 'final.md', OPUS, task, src, f"{SHARED['revise']}\n\n{writing}\n\n=====\n\n{pair}\n\n=====\n\nCHECK\n\n{ruled}")


JUDGE = ('You compare two readings of the same source for a demanding scholar. Which one tells that scholar more that is true, specific and not obvious, with claims the source supports, in a form that can be followed? '
         'Length is not a merit. Check claims against the source. Answer with JSON only: {"winner": "A"|"B"|"tie", "margin": "slight"|"clear", "reason": "...", "best_A": "...", "best_B": "...", "errors_A": ["..."], "errors_B": ["..."]}')


def judge(case: str, x: str, y: str, rnd: str, model: str) -> None:
    src = sources(case); name = {SONNET: 'sonnet56', ASTRA: 'astra63', GEMINI: 'gemini31'}[model]
    for a, b in ((x, y), (y, x)):
        ra, rb = ((OUT / rnd / case / z / 'final.md').read_text(encoding='utf-8') for z in (a, b)); d = OUT / rnd / case / 'judged'; d.mkdir(parents=True, exist_ok=True)
        call(d / f'{a}__{b}__{name}.json', model, JUDGE, src, f'READING A\n\n{ra}\n\n=====\n\nREADING B\n\n{rb}\n\n=====\n\nCompare them.', cache=True)


def report(rnd: str) -> None:
    for case in CASES:
        seen: dict = {}
        for f in sorted((OUT / rnd / case / 'judged').glob('*.json')):
            a, b, j = f.stem.split('__'); m = re.search(r'\{.*\}', f.read_text(encoding='utf-8'), re.S)
            try: v = json.loads(m.group(0))
            except Exception: print('unreadable', f); continue
            seen.setdefault((tuple(sorted((a, b))), j), []).append(({'A': a, 'B': b}.get(v['winner'], 'tie'), v.get('margin')))
        for (pair, j), rs in seen.items(): print(f"{case:13}{' vs '.join(pair):22}{j:10}", rs[0][0] if len({r[0] for r in rs}) == 1 and len(rs) == 2 else 'SPLIT' if len(rs) == 2 else 'one order', rs)
    print(f'API spend so far ${spent():.2f}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--cases', default=''); p.add_argument('--arms', default='plain4,engine4,engine1'); p.add_argument('--round', required=True); p.add_argument('--judge', action='store_true'); p.add_argument('--pairs', default='engine4:plain1,engine4:plain4,engine1:plain1'); p.add_argument('--judges', default='sonnet,astra'); p.add_argument('--report', action='store_true'); a = p.parse_args()
    cases = [c for c in a.cases.split(',') if c]
    if a.judge: jobs = [(judge, (c, *q.split(':'), a.round, {'sonnet': SONNET, 'astra': ASTRA, 'gemini': GEMINI}[j])) for c in cases for q in a.pairs.split(',') for j in a.judges.split(',')]
    else: jobs = [(run_arm, (c, arm, a.round)) for c in cases for arm in a.arms.split(',')]; first = [(run_arm, (c, 'plain1', a.round)) for c in cases]   # the drafts come first
    def safe(j):
        try: j[0](*j[1])
        except Exception as ex: print('FAILED', j[1], repr(ex)[:400], flush=True)
    if not a.report or cases:
        with ThreadPoolExecutor(5) as ex:
            if not a.judge: list(ex.map(safe, first))
            list(ex.map(safe, jobs))
    if a.report: report(a.round)
