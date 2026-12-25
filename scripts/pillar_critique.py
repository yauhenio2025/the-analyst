"""A critical reading beside a finished Stacks pillar: `logical_reading`'s four steps on the page, the thinker's passages and the texts that
carry the theory; every quotation found again by script; one file, critique.json, for Stacks to show (app/critique.py there).
Subscriptions only (Opus 5.6 through `claude -p` here, Astra 6.3 through `codex exec` on the Mac Studio). It reads the pillar's lane and
changes nothing in it but its own critique.json. Every answer is a file; a finished one is never asked again.

  python scripts/pillar_critique.py read <slug> [<slug> …]     # fetch, read, check; writes data/pillar_critiques/<slug>/v<N>/critique.json here
  python scripts/pillar_critique.py deliver <slug> [<slug> …]  # copy critique.json into the lane on desktop-proper
"""
from __future__ import annotations
import collections, json, pathlib, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import study_stacks_engines_2026_12_23 as S

HOST, LANES = 'desktop-proper', 'projects/zotero-stacks/data/theories'
OUT = S.OUT = pathlib.Path('/home/evgeny/projects/the-analyst/data/pillar_critiques')
WHOLE_EACH, WHOLE_ALL, PASSAGES = 170_000, 330_000, 260_000     # characters
CTX = """The subject is {author}'s theory of {subject}. `reconstruction` is a page already built from the whole corpus by many readers: propositions {first} to {last}, each with its history across the texts, and an account of how they hang together. It is NOT {author}'s text. `passages` holds {author}'s own words, the passages that carry the theory, in order of date. {n} of the texts that matter most follow complete.
Your reader wrote the reconstruction and knows it by heart. Restating, summarising or praising it is worth nothing to them. What is wanted is what it does not see: about {author}'s theory, shown from {author}'s own words, and naming the proposition it changes where there is one (as P6). What you say must be about the thought, not about the page's workmanship; but where the reconstruction reports the texts wrongly, say so and give the passage. Keep {author}'s own argument, what others say in the passages, and your own inference plainly apart.{ids}"""
IDS = " Many of the texts are not in English. Quote in English, and directly after each quotation give its source in square brackets: the passage's id as printed, [F123], or for a text given complete its name and page, [T1 p. 45]."
DIGEST = """Below is a critical essay on the theory of {author} on {subject}, and before it the page it answers. Prepare the summary that will stand above the essay.
`lead`: one or two plain sentences: the essay's strongest point.
`rows`: the 4 to 7 points at which the essay most changes a proposition, strongest first. `props`: the propositions, as ["P6"]; `says`: what the page holds there, at most 14 words; `answers`: what the essay answers, at most 26 words, no stronger than the essay makes it.
`corrections`: only places where the essay shows that the page reports the texts WRONGLY (a passage misread, a thing said to be missing that is there). `props`, `error`, `text` (what the text says). An objection to an argument is no correction. Usually there are none or one.
Plain words, no dashes, nothing the essay does not say. Answer with one JSON object: {{"lead": "", "rows": [{{"props": [], "says": "", "answers": ""}}], "corrections": [{{"props": [], "error": "", "text": ""}}]}}"""
PAGE = r'\[(?:p\. ?([\w–-]+) ?\| ?)?PDF p\. ?(\d+)\]'


def remote(py): return subprocess.run(['ssh', '-o', 'BatchMode=yes', HOST, f'cd ~/{LANES}/../.. && python3 -'], input=py, capture_output=True, text=True, check=True).stdout


def fetch(slug):
    rec = json.loads(remote(f"""
import json
from app import theories as T
la = T.lane({slug!r}); th = T.jread(la / 'theory.json'); r = T.theory_row({slug!r}); u = T.udb()
v = u.execute('SELECT version, author_id FROM theories WHERE slug=?', ({slug!r},)).fetchone(); u.close()
en = T.englished(v['author_id'], json.loads(json.dumps(th)))
print(json.dumps({{'slug': {slug!r}, 'version': v['version'], 'author_id': v['author_id'], 'author': r['author'], 'subject': r['subject'], 'page': T.page_text(en), 'props': [p['id'] for p in th['propositions']],
  'cited': sorted({{f['id'] for p in th['propositions'] for f in (p.get('best') or []) if f.get('id')}})}}))"""))
    d = OUT / slug / f"v{rec['version']}"; (d / 'lane').mkdir(parents=True, exist_ok=True)
    subprocess.run(['rsync', '-a', f'{HOST}:{LANES}/{slug}/findings.json', f'{HOST}:{LANES}/{slug}/texts', str(d / 'lane')], check=True)
    (d / 'record.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8'); return d, rec


def material(d, rec):
    own = json.loads((d / 'lane/findings.json').read_text(encoding='utf-8'))['own']; T = {}
    for f in own:
        p = d / 'lane/texts' / (f['uid'].replace(':', '_') + '.txt')
        if f['uid'] not in T and p.exists(): T[f['uid']] = p.read_text(encoding='utf-8')
    c = collections.Counter(f['uid'] for f in own if f['weight'] == 'central'); cited = set(rec['cited']); whole, size = [], 0
    for u, _n in c.most_common():      # the texts with the most central passages that can be read whole
        if u in T and len(T[u]) <= WHOLE_EACH and size + len(T[u]) <= WHOLE_ALL and len(whole) < 4: whole.append(u); size += len(T[u])
    rows, seen, size = [], set(), 0
    for f in sorted((f for f in own if f['weight'] == 'central' or f['id'] in cited), key=lambda f: f['id'] not in cited):
        k = S.squash(f['quote'])[:90]
        if f['uid'] in whole or k in seen: continue
        t = (f"[{f['id']}] {f.get('when') or f.get('year') or 'undated'} · {f['title'][:80]}, p. {f.get('page') or f.get('pdf_page')}" + (f" ({f['voice']} {f.get('whose') or ''})" if f.get('voice') not in ('own', None) else '') + '\n“' + re.sub(r'\s+', ' ', f['quote']) + '”')
        if size + len(t) > PASSAGES: break
        seen.add(k); size += len(t); rows.append((str(f.get('when') or f.get('year') or '9999'), t))
    title = {f['uid']: f['title'] for f in own}
    docs = {'reconstruction': rec['page'], 'passages': '\n\n'.join(t for _, t in sorted(rows, key=lambda x: x[0]))} | {f'T{i}': f'{title[u]}\n\n' + re.sub(r'\n{3,}', '\n\n', T[u]) for i, u in enumerate(whole, 1)}
    return own, T, title, whole, docs, len(rows)


def foreign(T): 
    t = ' '.join(x[len(x) // 3:len(x) // 3 + 20000] for x in T.values()).lower(); return len(re.findall(r'\b(the|of|and)\b', t)) / max(1, len(t.split())) < 0.07


def sources(body, own, T, title, whole):
    """Every quotation → the passage or the page it stands on, found by script; an id the writer gave is used where the words are a translation."""
    F, sq = {f['id']: f for f in own}, {}
    def marks(u):
        if u not in sq:
            out, at, cur = [], [], (None, None); n = 0
            for piece in re.split(r'(\[(?:p\. ?[\w–-]+ ?\| ?)?PDF p\. ?\d+\])', T[u]):
                m = re.fullmatch(PAGE, piece)
                if m: cur = (m.group(1), int(m.group(2))); at.append((n, cur)); continue
                s = S.squash(re.sub(r'[\u00ad¬]\s*|-\s*\n\s*', '', piece)); out.append(s); n += len(s)
            sq[u] = (''.join(out), at)
        return sq[u]
    qf = [(S.squash(f['quote'].replace('\u00ad', '').replace('¬', '')), f) for f in own]
    def ref(u, pg, pdf, f=None): return {'uid': u, 'title': title.get(u, ''), 'when': (f or next((x for x in own if x['uid'] == u), {})).get('when') or (f or {}).get('year'), 'page': pg, 'pdf_page': pdf}
    found, lost = {}, []
    for m in re.finditer(r'["“]([^"“”]{3,}?)["”]((?:\s*\[(?:F\d+|T\d+ p\. ?\d+)[^\]]*\])?)', body):
        q, given = m.group(1), m.group(2); parts = [S.squash(x) for x in re.split(r'…|\.\.\.|\[[^\]]*\]', q)]; parts = [p for p in parts if p]; long = max(parts, key=len) if parts else ''
        if q in found or not long: continue
        hit = None; g = re.search(r'F\d+', given); t = re.search(r'T(\d+) p\. ?(\d+)', given)
        if g and g.group() in F: f = F[g.group()]; hit = ref(f['uid'], f.get('page'), f.get('pdf_page'), f) | {'original': f['quote']}
        elif t and int(t.group(1)) <= len(whole): hit = ref(whole[int(t.group(1)) - 1], None, int(t.group(2)))
        else:
            f = next((f for s, f in qf if long in s), None)
            if f: hit = ref(f['uid'], f.get('page'), f.get('pdf_page'), f)
            for u in ([] if hit else [*whole, *(x for x in T if x not in whole)]):
                s, at = marks(u); i = s.find(long)
                if i >= 0: pg = next((c for n, c in reversed(at) if n <= i), (None, None)); hit = ref(u, *pg); break
        if not hit and len(long) >= 36:      # a misprint or a scanning error inside the passage: one half of the quotation is enough to place it
            for half in (long[:max(18, len(long) // 2)], long[-max(18, len(long) // 2):]):
                u = next((u for u in [*whole, *(x for x in T if x not in whole)] if half in marks(u)[0]), None)
                if u: s, at = marks(u); i = s.find(half); hit = ref(u, *next((c for n, c in reversed(at) if n <= i), (None, None))); break
        if hit: found[q] = hit
        else: lost.append(q)
    return found, lost


CEILING = 0.90      # of the week's Claude allowance: past it no new pillar is started (the user's own work comes first)
def week():
    r = subprocess.run(['claude', '-p', '--model', 'claude-haiku-5-5', '--safe-mode', '--strict-mcp-config', '--tools', '', '--no-session-persistence', '--output-format', 'stream-json', '--verbose'],
                       input='Reply with: ok', capture_output=True, text=True, env=S.ENV, cwd=S.EMPTY, timeout=120).stdout
    seen = [json.loads(x)['rate_limit_info'] for x in r.splitlines() if '"rate_limit_event"' in x]
    return max([(i.get('unifiedWindows') or {}).get('seven_day', {}).get('utilization') or 0 for i in seen] or [0])


def read(slug):
    used = week()
    if used >= CEILING: print('NOT STARTED', slug, f'week at {used}', flush=True); return
    d, rec = fetch(slug); own, T, title, whole, docs, n = material(d, rec); abroad = foreign(T)
    print(slug, 'v', rec['version'], {k: len(v) for k, v in docs.items()}, n, 'passages', 'translated' if abroad else '', flush=True)
    ctx = CTX.format(author=rec['author'], subject=rec['subject'], first=rec['props'][0], last=rec['props'][-1], n=len(whole), ids=IDS if abroad else '')
    essay = S.engine(d, 'logical_reading', docs, ctx, folder=d / 'lane/texts')
    dig = S.js(S.opus(d / 'digest.json', 'You are exact.', DIGEST.format(author=rec['author'], subject=rec['subject']) + f"\n\nTHE PAGE\n\n{rec['page']}\n\nTHE ESSAY\n\n{essay}", 'medium'))
    extra = d / 'corrections_checked.json'      # corrections found and checked by hand, in the same shape
    if extra.exists(): dig['corrections'] += json.loads(extra.read_text(encoding='utf-8'))
    head, body = essay.strip().split('\n', 1); found, lost = sources(body, own, T, title, whole)
    out = {'slug': slug, 'pillar_version': rec['version'], 'author': rec['author'], 'author_id': rec['author_id'], 'subject': rec['subject'], 'made': time.strftime('%Y-%m-%d'), 'engine': 'logical_reading',
           'models': {'writer': S.OPUS, 'second reader': S.ASTRA}, 'title': head.lstrip('# ').strip(), **dig, 'body': body.strip(), 'sources': found, 'not_found': lost, 'translated': abroad,
           'read': {'passages': n, 'whole': [{'uid': u, 'title': title[u]} for u in whole]}}
    (d / 'critique.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('READY', slug, len(body.split()), 'words;', len(found), 'quotations placed,', len(lost), 'not found:', lost[:8], '|', len(dig['rows']), 'rows', len(dig['corrections']), 'corrections', flush=True)


def deliver(slug):
    f = max((OUT / slug).glob('v*/critique.json'), key=lambda p: int(p.parent.name[1:])); json.loads(f.read_text(encoding='utf-8'))
    subprocess.run(['scp', '-q', str(f), f'{HOST}:{LANES}/{slug}/critique.json.new'], check=True)
    subprocess.run(['ssh', '-o', 'BatchMode=yes', HOST, f'mv ~/{LANES}/{slug}/critique.json.new ~/{LANES}/{slug}/critique.json'], check=True); print('delivered', slug, f)


if __name__ == '__main__':
    do = {'read': read, 'deliver': deliver}[sys.argv[1]]
    with ThreadPoolExecutor(3) as ex: S.each(do, sys.argv[2:], 3)
