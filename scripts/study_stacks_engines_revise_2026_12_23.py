"""The engines' surviving findings put through Stacks' own revision round, on a copy, beside an ordinary round from the same page. Arg: ordinary | engines | judge."""
import json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import study_stacks_engines_2026_12_23 as s
R, SLUG = s.P / 'replica', 'markus-on-planning-and-its-shortfalls'; ARM = sys.argv[1]
CARRIED = """## What readers of his texts found that this proposition does not say
These are claims by readers who had the texts, each with its passage; each may be wrong, overstated or already met.
{items}
Settle each from the passages. Where one is right, the proposition must carry it: restate the proposition if its wording stands in the way, otherwise put it in `nuance`, `tensions` or `undeveloped`, whichever it is. Where the passages do not bear it out, leave it out and say so in `why`. A consequence he does not draw himself is given as that, never as his view.
"""
WRITER = """## What readers of his texts found, put to the tests of the propositions named
Use each only as far as the tested propositions below now carry it; where it changes how several propositions hang together, let the essay, the chain and the open questions show that. A consequence he does not draw himself is given as that.
{items}
"""


def round_(arm):
    os.environ['REPLICA_DATA'] = str(R / f'data_{arm}'); sys.path.insert(0, str(R)); import app.theories as T
    row = json.loads((R / 'row.json').read_text()); u = T.udb(); u.execute('INSERT OR REPLACE INTO theories(%s) VALUES (%s)' % (','.join(row), ','.join('?' * len(row))), list(row.values())); u.commit(); u.close()
    found = [x for x in json.loads((s.P / 'surviving.json').read_text()) if x['arm'] in ('genealogical', 'logical', 'dialectical')] if arm == 'engines' else []
    texts = {p.stem: s.squash(p.read_text()) for p in (s.P / 'lane/texts').glob('*.txt')}; titles = {x['uid'].replace(':', '_'): f"{x['title']}, {x.get('year')}" for x in json.loads((s.P / 'lane/corpus.json').read_text())['own']}
    by, items = {}, []
    for x in found:
        qs = [f"“{q}” ({next((titles.get(k, k) for k, t in texts.items() if s.held(q, t)), 'in the passages')})" for q in x.get('quotes') or [] if any(s.held(q, t) for t in texts.values())]
        line = f"- {x['claim']}\n  Rests on: {' / '.join(qs)}\n  A checker: {x['verdicts']['astra']['truth']}; {x['verdicts']['astra']['why']}"
        props = sorted({p for w in x['verdicts'].values() for p in re.findall(r'P\d+', w['changes'].split('should')[0] if 'should' in w['changes'] else w['changes'][:60])} | set(x.get('props') or []), key=lambda p: int(p[1:]))
        items.append(f"[{', '.join(props)}] {line[2:]}"); [by.setdefault(p, []).append(line) for p in props]
    fill = T.fill
    def filled(name, **kw):
        if name == 'test' and by.get(kw['pid']): kw['objection'] = (kw.get('objection') or '') + CARRIED.format(items='\n'.join(by[kw['pid']]))
        if name == 'compose' and items: kw['faults'] = (kw.get('faults') or '') + WRITER.format(items='\n'.join('- ' + i for i in items))
        return fill(name, **kw)
    T.fill = filled; print(arm, len(found), 'findings to', {k: len(v) for k, v in by.items()}, flush=True)
    def go(slug, stage, need, effort='high', skip=''):
        d = T.fleet_dir(slug, stage); names = T.open_jobs(slug, stage); print(arm, stage, len(names), 'reads', flush=True)
        def one(n):
            j = s.js(s.astra(R / f'answers_{arm}' / f'{stage}_{n}.json', 'You are an exact intellectual historian.', (d / 'jobs' / f'{n}.prompt.md').read_text(encoding='utf-8'), 'xhigh')); assert need in j
            (d / 'out' / f'{n}.json').write_text(json.dumps(j, ensure_ascii=False), encoding='utf-8')
        s.each(one, names, 6); return ''
    T.go = go; T.fleet = lambda *a, **k: ''
    print(arm, {k: v for k, v in T.revise(SLUG).items() if k != 'stored'}, flush=True)
    th = T.assemble(SLUG); (s.P / f'revised_{arm}.json').write_text(json.dumps(th, ensure_ascii=False)); (s.P / f'revised_{arm}.txt').write_text(T.page_text(th)); print(arm, th['title'], '|', th['cold_read'] and th['cold_read'].get('lines'), flush=True)


ASK = """A and B are two versions of a page that reconstructs György Márkus's theory of planning from his texts; both were revised from the same earlier page. His own words are above. Which would a scholar of Márkus rather have? Judge (1) what each lets one understand about the theory that the other does not; (2) fidelity: a claim given as his that his words do not carry, or a consequence of the reconstructor's own passed off as his, counts heavily; (3) whether the propositions and the essay hang together. Length and polish count for nothing.
Answer with one JSON object: {"winner": "A"|"B"|"tie", "margin": "slight"|"clear", "only_in_A": "...", "only_in_B": "...", "worst_fault_A": "...", "worst_fault_B": "...", "reason": "three sentences"}"""


def short(arm):
    if arm == 'before': th = json.loads((s.P / 'lane/theory.json').read_text())
    else: th = json.loads((s.P / f'revised_{arm}.json').read_text())
    out = [f"# {th['title']}", th['thesis'], th['statement'], '## Propositions']
    for p in th['propositions']:
        out.append(f"### {p['id']} — {p['statement']}\n{p.get('nuance') or ''}\nUndeveloped: {p.get('undeveloped') or '—'}\nTensions: " + ('; '.join(f"with {e.get('with')}: {e.get('what')}" for e in p.get('tensions') or []) or '—'))
    ch = (th.get('figures') or {}).get('chain') or {}
    return '\n\n'.join(out + ['## The argument as a chain'] + [f"{i}. {x['text']}" + (f" [question: {x['question'].get('text')}]" if x.get('question') else '') for i, x in enumerate(ch.get('steps') or [], 1)] + ['## Open questions'] + [f'- {q}' for q in th.get('open_questions') or []])


def judge():
    src = (s.P / 'plain/receipts/final.json'); body = json.loads(src.read_text())['user']; docs = body[body.index('<document key="passages">'):body.rindex('</document>') + 11]
    def one(j):
        who, a, b = j; v = s.js((s.astra if who == 'astra' else s.opus)(s.P / f'page_{who}_{a}__{b}.json', 'You are a demanding scholarly critic.', f'{docs}\n\n{ASK}\n\nVERSION A\n\n{short(a)}\n\n=====\n\nVERSION B\n\n{short(b)}'))
        print(who, a, 'v', b, '| winner', {'A': a, 'B': b}.get(v['winner'], 'tie'), v['margin'], '|', json.dumps({k: v[k] for k in v if k not in ('winner', 'margin')}, ensure_ascii=False), flush=True)
    s.each(one, [(w, *o) for w in ('astra', 'opus') for o in (('ordinary', 'engines'), ('engines', 'ordinary'))], 4)


judge() if ARM == 'judge' else round_(ARM)
