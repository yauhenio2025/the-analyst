"""Two trials of the reading engines on the user's own material (23 Dec 2026). Subscriptions only: Opus 5.6 through `claude -p` on this machine's login,
Astra 6.3 through `codex exec` on the Mac Studio's login. Every answer is a file; a finished one is never asked again.

  python scripts/study_stacks_engines_2026_12_23.py varoufakis   # where the technofeudal argument comes from in his earlier books
  python scripts/study_stacks_engines_2026_12_23.py pillar       # three engines on a finished Stacks theory (Márkus on planning) beside one plain request
"""
from __future__ import annotations
import json, os, pathlib, random, re, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.operationalizations.registry import get_operationalization_registry
from src.stages import reading_composer as rc

OUT = pathlib.Path('/home/evgeny/projects/the-analyst/data/study/stacks_engines_2026_12_23')
BOOKS = pathlib.Path('/home/evgeny/projects/varoufakis/books/varoufakis')
OPUS, ASTRA = 'claude-opus-5-6', 'gpt-6.3-astra'
ENV = {k: v for k, v in os.environ.items() if k not in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'OPENAI_API_KEY', 'CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT')} | {'CLAUDE_CODE_MAX_OUTPUT_TOKENS': '64000'}
EMPTY = tempfile.mkdtemp(); STOP = threading.Event(); ASTRA_SLOTS, OPUS_SLOTS = threading.Semaphore(6), threading.Semaphore(4)
NOTOOLS = '\n\nEverything you need is in this message: run no command and open no file. Give the answer itself as your final message, with nothing before or after it.'


def save(path, rec, text):
    (path.parent / 'receipts').mkdir(parents=True, exist_ok=True)
    (path.parent / 'receipts' / f'{path.stem}.json').write_text(json.dumps(rec | {'answer': text}, indent=1, ensure_ascii=False), encoding='utf-8')
    path.write_text(text, encoding='utf-8'); print(time.strftime('%H:%M:%S'), path.relative_to(OUT), rec['model'], len(text.split()), 'words', rec['seconds'], 's', rec.get('note', ''), flush=True)


def opus(path, system, user, effort='high', folder=None):
    """`folder`: the reader may search the texts in it (Read, Grep, Glob; nothing else)."""
    if path.exists() and path.stat().st_size > 50: return path.read_text(encoding='utf-8')
    with OPUS_SLOTS:
        if STOP.is_set(): raise RuntimeError('stopped')
        t0, text, rec = time.time(), '', {'model': OPUS, 'effort': effort, 'system': system, 'user': user, 'folder': str(folder or '')}
        r = subprocess.run(['claude', '-p', '--model', OPUS, '--effort', effort, '--safe-mode', '--strict-mcp-config', '--tools', 'Read,Grep,Glob' if folder else '', '--no-session-persistence',
                            '--output-format', 'stream-json', '--verbose', '--system-prompt', system], input=user, capture_output=True, text=True, env=ENV, cwd=folder or EMPTY, timeout=3000)
    calls = 0
    for line in r.stdout.splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('subtype') == 'init': rec['key_source'] = e.get('apiKeySource')
        if e.get('type') == 'assistant': calls += sum(b.get('type') == 'tool_use' for b in e['message'].get('content') or [])
        if e.get('type') == 'rate_limit_event':
            rec['limits'] = e['rate_limit_info']
            if e['rate_limit_info'].get('isUsingOverage'): STOP.set()
        if e.get('type') == 'result': text = e.get('result') or ''; rec.update(is_error=e.get('is_error'), stop_reason=e.get('stop_reason'), usage=e.get('usage'))
    if rec.get('key_source') not in (None, 'none'): STOP.set(); raise RuntimeError(f"a key was used: {rec['key_source']}")
    rec.update(seconds=round(time.time() - t0), note=f"{calls} searches, week {((rec.get('limits') or {}).get('unifiedWindows') or {}).get('seven_day', {}).get('utilization')}")
    if not text or rec.get('is_error') or rec.get('stop_reason') not in (None, 'end_turn'): raise RuntimeError(f'{path}: {rec.get("stop_reason")} {text[:300]} {r.stderr[-300:]}')
    save(path, rec, text); return text


def astra(path, system, user, effort='high'):
    if path.exists() and path.stat().st_size > 50: return path.read_text(encoding='utf-8')
    with ASTRA_SLOTS:
        if STOP.is_set(): raise RuntimeError('stopped')
        t0, text, rec = time.time(), '', {'model': ASTRA, 'effort': effort, 'system': system, 'user': user}
        for attempt in range(4):      # the Mac refuses a burst of new connections: wait and try again
          if attempt: time.sleep(10 * attempt + random.random() * 10)
          r = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=30', 'mac-studio', f'cd ~/fleet/engines_1223 && codex exec -m {ASTRA} -c model_reasoning_effort={effort} --skip-git-repo-check --sandbox read-only --ephemeral --json -'],
                           input=f'{system}\n\n{user}{NOTOOLS}', capture_output=True, text=True, timeout=3000)
          if r.returncode != 255: break
    for line in r.stdout.splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('type') == 'item.completed' and e['item'].get('type') == 'agent_message': text = e['item']['text']
        if e.get('type') == 'turn.completed': rec['usage'] = e['usage']
        if e.get('type') in ('error', 'turn.failed'): rec['error'] = json.dumps(e)[:500]
    rec['seconds'] = round(time.time() - t0)
    if not text or 'usage' not in rec:
        if 'limit' in str(rec.get('error')): STOP.set()
        raise RuntimeError(f"{path}: {rec.get('error')} {r.stderr[-300:]}")
    save(path, rec, text); return text


def js(t): return json.loads(t[t.index('{'):t.rindex('}') + 1], strict=False)
SQ = re.compile(r'[^0-9a-zà-ÿЀ-ӿ]+')
def squash(t): return SQ.sub('', t.lower().replace('ﬁ', 'fi').replace('ﬂ', 'fl'))
def held(quote, sq):
    """Every piece of a quotation (cut at an ellipsis) is in the text, letters and digits only."""
    parts = [squash(x) for x in re.split(r'…|\.\.\.|\[[^\]]*\]', quote)]; parts = [x for x in parts if len(x) > 11]
    return bool(parts) and all(x in sq for x in parts)
def each(fn, items, n=8):
    def safe(x):
        try: return fn(x)
        except Exception as ex: print('FAILED', str(x)[:80], repr(ex)[:400], flush=True)
    with ThreadPoolExecutor(n) as ex: return list(ex.map(safe, items))
def spec(key): return get_operationalization_registry().get(key).process.reading


def engine(d, key, docs, context, folder=None):
    """The service's four steps with its own prompts; the second reader is Astra 6.3 instead of Fable 5.2 (the user's choice of models)."""
    s = spec(key); p1, p2 = rc.draft_prompt(key, s, docs, context), rc.second_reader_prompt(key, s, docs, context)
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(opus, d / '1_draft.md', p1.system, p1.user), ex.submit(astra, d / '2_second_reader.md', p2.system, p2.user); draft, cards = a.result(), b.result()
    p = rc.check_prompt(key, docs, draft, cards)
    look = ("\n\nThe complete text of every work, one file each with its pages marked, is in the current folder. Before you let stand any claim that something is first, new, absent, dropped or never said, "
            "search those files for it (several words and spellings), and read around what you find.") if folder else ''
    ruled = opus(d / '3_check.md', p.system, p.user + look, folder=folder)
    p = rc.revise_prompt(key, s, docs, draft, cards, ruled, context); return opus(d / 'final.md', p.system, p.user)


# ---------------------------------------------------------------------------------------------------- Varoufakis
V = OUT / 'varoufakis'
WORKS = {  # key: (file, title, date as the reader should take it)
    'foundations_1998': ('Varoufakis - Foundations of Economics - 1998.pdf', "Foundations of Economics: A Beginner's Companion", '1998'),
    'game_theory_2003': ('Varoufakis & Hargreaves Heap - Game Theory - 2003.pdf', 'Game Theory: A Critical Introduction, with Shaun Hargreaves Heap', '1995, revised 2004 (this copy: e-library 2003)'),
    'minotaur_2011': ('Varoufakis - The Global Minotaur - 2011.pdf', 'The Global Minotaur', '2011'),
    'indeterminacy_2014': ('Varoufakis - Economic Indeterminacy - 2014.pdf', 'Economic Indeterminacy', '2014, a collection reworking papers written from the late 1980s on'),
    'europe_after_2015': ('Varoufakis - Europe After the Minotaur - 2015.pdf', 'Europe after the Minotaur (extracts from the updated Global Minotaur, with a new preface and postscript)', '2015'),
    'weak_suffer_2016': ('Varoufakis - And the Weak Suffer What They Must - 2016.pdf', 'And the Weak Suffer What They Must?', '2016'),
    'daughter_2017': ('Varoufakis - Talking to My Daughter - 2017.pdf', 'Talking to My Daughter About the Economy', '2017 in English; the Greek original is of 2013'),
    'adults_2017': ('Varoufakis - Adults in the Room - 2017.pdf', 'Adults in the Room', '2017'),
    'munk_2019': ('Varoufakis et al - The Future of Capitalism (Munk Debates) - 2019.pdf', 'The Future of Capitalism (Munk Debate; four debaters, only Varoufakis counts)', '2019'),
    'another_now_2020': ('Varoufakis - Another Now - 2020.pdf', 'Another Now (a novel: characters speak)', '2020'),
}
TF = ('Varoufakis - Technofeudalism - 2023.pdf', 'Technofeudalism', '2023')


def paged(file):
    t = subprocess.run(['pdftotext', str(BOOKS / file), '-'], capture_output=True, text=True).stdout
    return ''.join(f'\n[PDF p. {i}]\n{x.strip()}\n' for i, x in enumerate(t.split('\f'), 1) if x.strip())


MAP = """Below is the whole of Yanis Varoufakis's Technofeudalism (2023). Other readers will search his earlier books for where its argument comes from; your map is what they start from.
Break the argument into 12 to 18 ELEMENTS: the claims, concepts, historical schemas, stories, images and proposals the technofeudal argument needs. Separate what is easily run together (for instance: what makes feudal rent differ from profit; who does the unpaid work; what central banks' money did). Include devices of exposition that carry argument, and the political programme. For each: `id` (e1, e2 …), `name` (two to six words), `claim` (what the book asserts, one or two sentences), `job` (what in the argument fails without it), `quote` (verbatim, 12 to 60 words), `page` (from the nearest marker before it), `looks_like` (how the same thought might appear in earlier work under other names: words, examples, opponents).
Also `own_account`: every place where the book itself says where a thought came from, credits someone, or refers to his own earlier books or views: [{"what", "quote", "page"}].
Answer with one JSON object: {"elements": [...], "own_account": [...]}"""

SCOUT = """You help an intellectual historian find where the argument of Yanis Varoufakis's Technofeudalism (2023) comes from in his own earlier work. You read ONE stretch of ONE earlier book, below: {title}, {date}{part}.
First the 2023 argument, broken into elements by another reader:

{elements}

Read the whole stretch closely. Return the passages that matter for the ORIGIN of that argument, up to 16, the best you have; none is a good answer when there is nothing. What counts:
- anticipates: an element is already here, in the same or in other words. Say what it does HERE, which may be another job for another conclusion.
- raw material: a schema, story, image, distinction or example that the 2023 book will reuse, although nothing about technofeudalism is said.
- stands against: something asserted here that the 2023 argument has to give up, reverse or pass over in silence (for instance, a claim about what capitalism is, about profit, rent, markets, labour, the state or technology that cannot hold together with it).
- source: a thinker, book or tradition he leans on here for something that becomes an element.
- unlisted: something the map of elements has missed but that plainly returns in the argument as mapped.
A shared word is not an anticipation: feudalism, rent, power or platform must do comparable work. Do not supply anything from memory. In a dialogue, novel or debate say who speaks and whether Varoufakis stands behind it.
For each: `element` (an id, or "unlisted"), `kind`, `here` (one or two sentences: what is asserted here and what it is for), `change` (one sentence: what is different from 2023), `quote` (verbatim, 15 to 80 words, copied character for character; a script discards a quotation it cannot find), `page` (the nearest [PDF p. N] before it: N), `speaker`, `weight` (central | supporting | passing).
Answer with one JSON object: {{"findings": [...], "summary": "up to 60 words: what this stretch contributes to the origin of the argument, or that it contributes nothing"}}

THE TEXT

{text}"""

ASK = """The material: `technofeudalism_2023` is Yanis Varoufakis's Technofeudalism complete. `earlier_passages` holds passages from ten earlier books of his (1998 to 2020), found by readers who went through every page of them, in order of date, each with its page and the text around it; the lines beginning "Reader" are those readers' notes and not his words.
What is wanted is a memo on where the technofeudal argument comes from: its origins and sources in his work before this book. Which parts of it were already there, since when, and doing what job for which conclusion? What had to change, and what did he have to give up or stop saying, for them to become this argument? What is new in 2023? Whom does he draw on, named and unnamed? Give every quotation from him its work and page, thus: (Global Minotaur, p. 23); the page numbers are those of the PDF files. The dates matter: the reader must be able to see the order in which the pieces arrived."""


SORT = """Readers went through every page of ten earlier books by Yanis Varoufakis looking for the origins of the argument of Technofeudalism (2023), which has these elements:

{elements}

Their passages are below, numbered, in order of date. They overlap and are of very unequal worth. Choose what a historian needs to write where the argument came from: at most 210 passages. For each element keep the EARLIEST real form, each later one that adds or changes something, and what stands against it; keep sources he names; keep what no element covers if it matters. Drop repetitions, shared words without shared work, and remote analogies. Do not favour the well-known books: an early or unexpected passage that does the same work is worth more than a late one that repeats it.
Answer with one JSON object: {{"keep": [numbers], "decisive": [the 60 numbers at most that deserve to be read with their surrounding text]}}"""


def repeated(tf, T):
    """Sentences of the 2023 book that stand, or nearly, in an earlier one."""
    import difflib
    def sents(t):
        out, pg = [], '?'
        for piece in re.split(r'(\[PDF p\. \d+\])', t):
            m = re.fullmatch(r'\[PDF p\. (\d+)\]', piece)
            if m: pg = m.group(1); continue
            for s in re.split(r'(?<=[.!?])[’”"\']?\s+', re.sub(r'\s+', ' ', piece)):
                w = re.findall(r'[a-z]+', s.lower())
                if len(w) >= 9: out.append((pg, s.strip(), w))
        return out
    new = sents(tf); found = []
    for k in WORKS:
        old, index = sents(T[k]), {}
        for j, (_, _, w) in enumerate(old):
            for g in zip(w, w[1:], w[2:], w[3:]): index.setdefault(g, set()).add(j)
        for pg, s, w in new:
            hits = {}
            for g in zip(w, w[1:], w[2:], w[3:]):
                js_ = index.get(g, ())
                if len(js_) < 6:
                    for j in js_: hits[j] = hits.get(j, 0) + 1
            for j in sorted(hits, key=hits.get, reverse=True)[:2]:
                r = difflib.SequenceMatcher(None, w, old[j][2], autojunk=False).ratio()
                if r >= .55 and not re.search(r'all rights reserved|penguin|copyright|isbn|publish', s, re.I): found.append((k, r, f'- {WORKS[k][1]}, p. {old[j][0]}: “{old[j][1][:400]}”\n  Technofeudalism, p. {pg}: “{s[:400]}”')); break
    return [x for _, _, x in found]


def varoufakis():
    texts = V / 'texts'; texts.mkdir(parents=True, exist_ok=True)
    for k, (f, *_ ) in (WORKS | {'technofeudalism_2023': TF}).items():
        if not (texts / f'{k}.txt').exists(): (texts / f'{k}.txt').write_text(paged(f), encoding='utf-8')
    T = {p.stem: p.read_text(encoding='utf-8') for p in texts.glob('*.txt')}; tf = T['technofeudalism_2023']
    six = ['minotaur_2011', 'weak_suffer_2016', 'daughter_2017', 'munk_2019', 'another_now_2020']
    plain_docs = {k: T[k] for k in six} | {'technofeudalism_2023': tf}
    plain_ask = ("Write a memo on the origins and sources of the technofeudal argument of Technofeudalism (2023) in Yanis Varoufakis's earlier work, before that book. The books are above. "
                 "Give every quotation its work and page, thus: (Global Minotaur, p. 23), using the PDF pages marked in the text.\n\n" + rc.blocks()['writing'].format(words='2,300 to 3,000'))
    pool = ThreadPoolExecutor(1); one_shot = pool.submit(lambda: each(lambda _: opus(V / 'one_shot.md', 'You are an expert in intellectual history.', f'{rc.source_text(plain_docs)}\n\n{plain_ask}'), [0]))
    m = js(opus(V / 'map.json', 'You are an exact reader of arguments.', f'{MAP}\n\n<document key="technofeudalism_2023">\n{tf}\n</document>')); sq = {k: squash(re.sub(r'\[PDF p\. \d+\]', '', t)) for k, t in T.items()}
    print('map:', len(m['elements']), 'elements; quotes held', sum(held(e['quote'], sq['technofeudalism_2023']) for e in m['elements']), '| own account', len(m['own_account']), flush=True)
    elements = '\n'.join(f"- {e['id']} · {e['name']}: {e['claim']} (Might look like: {e['looks_like']})" for e in m['elements'])
    jobs = []
    for k, (_, title, date) in WORKS.items():
        pages, parts, cur = re.split(r'(?=\n\[PDF p\. \d+\]\n)', T[k]), [], ''
        size = len(T[k]) / max(1, round(len(T[k]) / 170000)) + 3000
        for p in pages:
            if cur and len(cur) + len(p) > size: parts.append(cur); cur = ''
            cur += p
        parts.append(cur)
        jobs += [(k, i, len(parts), title, date, p) for i, p in enumerate(parts, 1)]
    print(len(jobs), 'stretches to read', flush=True)
    each(lambda j: astra(V / 'scouts' / f'{j[0]}_{j[1]}.json', 'You are an exact reader.', SCOUT.format(title=j[3], date=j[4], part=f', part {j[1]} of {j[2]}' if j[2] > 1 else '', elements=elements, text=j[5])), jobs, 6)
    rows, lost = [], 0
    for k, i, *_r in jobs:
        f = V / 'scouts' / f'{k}_{i}.json'
        if not f.exists(): print('NOT READ', k, i); continue
        for x in js(f.read_text(encoding='utf-8'))['findings']:
            if not held(x['quote'], sq[k]): lost += 1; continue
            rows.append(x | {'work': k})
    print(len(rows), 'passages kept,', lost, 'dropped (words not in the text)', flush=True)
    names = {e['id']: e['name'] for e in m['elements']}
    def around(k, x, pad):
        t = T[k]; words = [re.escape(w) for w in re.findall(r'\w+', re.split(r'…|\.\.\.', x['quote'])[0])[:7]]
        hit = re.search(r'\W+'.join(words), t) if words else None
        if not hit: return x['quote'], x.get('page')
        a, b = max(0, hit.start() - pad), min(len(t), hit.start() + len(x['quote']) + pad); pg = re.findall(r'\[PDF p\. (\d+)\]', t[:hit.start()])
        return re.sub(r'\s+', ' ', t[a:b]).strip(), pg[-1] if pg else x.get('page')
    rows.sort(key=lambda x: list(WORKS).index(x['work']))
    def entry(x, pad):
        txt, pg = around(x['work'], x, pad); x['page'] = pg
        return (f"[{x['n']}] {WORKS[x['work']][1]} ({WORKS[x['work']][2]}), p. {pg}" + (f", {x['speaker']} speaking" if x.get('speaker') and 'arouf' not in x['speaker'] else '')
                + f"\n“… {txt} …”\nReader: {x['kind']} · {names.get(x['element'], x['element'])} · {x['here']} Different in 2023: {x['change']}")
    for n, x in enumerate(rows, 1): x['n'] = n
    whole = '\n\n'.join(entry(x, 60) for x in rows); (V / 'dossier_all.md').write_text(whole, encoding='utf-8')
    (V / 'passages.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    keep = js(opus(V / 'sorted.json', 'You are an exact historian of ideas.', SORT.format(elements=elements) + '\n\nTHE PASSAGES\n\n' + whole))
    ids = {int(i) for i in keep['keep']}; top = {int(i) for i in keep['decisive']}; print(len(ids | top), 'passages chosen,', len(top), 'decisive', flush=True)
    doss = '\n\n'.join(entry(x, 450 if x['n'] in top else 120) for x in rows if x['n'] in ids | top)
    again = repeated(tf, T); print(len(again), 'sentences of the 2023 book found again in earlier ones', flush=True)
    if again: doss = 'SENTENCES OF THE 2023 BOOK THAT REPEAT OR REWORK A SENTENCE OF AN EARLIER ONE (lined up by a script)\n' + '\n'.join(again) + '\n\nPASSAGES FROM THE EARLIER BOOKS\n\n' + doss
    (V / 'dossier.md').write_text(doss, encoding='utf-8'); print('dossier', len(doss), 'characters', flush=True)
    if len(doss) > 340000: raise SystemExit('dossier too large for one reading')
    engine(V / 'engine', 'genealogical_reading', {'earlier_passages': doss, 'technofeudalism_2023': tf}, ASK, folder=texts); one_shot.result()


# ---------------------------------------------------------------------------------------------------- a finished pillar
P = OUT / 'pillar'
FULL = {'em:F2RPRZ2D': 'planning_the_crisis_1981', 'em:WEIXDQKH': 'western_marxism_and_eastern_societies_1982', 'em:RT5SURL2': 'the_project_called_socialism_1984', 'em:MMRK4RYD': 'practical_social_rationality_2_1980'}
PCTX = """The subject is György Márkus's theory of planning and its shortfalls. `reconstruction` is a page already built from his whole corpus by many readers: eighteen propositions P1 to P18, each with its history across his texts, and an essay. It is NOT his text. `passages` holds his own words, the passages that carry the theory, in order of date. Four of his essays follow complete.
Your reader wrote the reconstruction and knows it by heart. Restating, summarising or praising it is worth nothing to them. What is wanted is what it does not see: about Márkus's theory, shown from his own words, and naming the proposition it changes where there is one (as P6). What you say must be about his thought, not about the page's workmanship."""
PLAIN = "You are an expert on György Márkus and the Budapest School. Say what most improves our understanding of his theory of planning beyond what the reconstruction already says."
LIST = """Below is an essay about a thinker. List the separate findings it makes, 6 to 12, in its own order. For each: `claim` (one or two sentences, exactly as strong as the essay makes it, understandable without the essay), `quotes` (up to two short quotations from the thinker that the essay rests it on, verbatim), `props` (propositions such as P6 that it says it changes; may be empty). Add nothing and judge nothing. Leave out any remark on how the essay was made.
Answer with one JSON object: {"findings": [...]}

"""
JUDGE = """`reconstruction` is a page on György Márkus's theory of planning. `passages` and the essays after it are his own words. At the end stand {n} claims about his theory, from several readers, in random order. Judge each by itself against the source; you do not know who made it. Search the reconstruction fully before calling anything new.
- `novelty`: "there" (the reconstruction already says it, perhaps in other words: name the place) | "sharper" (the reconstruction has the material or half the thought; this adds a real step) | "new" (it is not there).
- `truth`: "holds" | "narrower" (true in a weaker form: give it) | "fails" (name the passage that defeats it) | "outside" (rests on knowledge the source cannot settle: say whether you recall it yourself).
- `weight`: 0 (nothing changes) | 1 (a worthwhile remark) | 2 (a proposition, or the way several hang together, must be stated differently) | 3 (it changes what one takes the theory to be).
- `changes`: the proposition(s) and, in one sentence, how they would have to be restated; empty for weight 0 and 1.
- `why`: one sentence with the deciding passage.
Be strict: most claims made by readers who have been told to find something new are neither new nor weighty.
Answer with one JSON object: {{"verdicts": [{{"id": "C1", "novelty": "", "truth": "", "weight": 0, "changes": "", "why": ""}}, …]}}"""


def pillar():
    F = json.loads((P / 'lane/findings.json').read_text(encoding='utf-8'))
    full = {FULL[u]: re.sub(r'\n{3,}', '\n\n', (P / 'lane/texts' / (u.replace(':', '_') + '.txt')).read_text(encoding='utf-8')) for u in FULL}
    rows, seen = [], set()
    for f in sorted(F['own'], key=lambda f: (f.get('when') or f.get('year') or 9999)):
        s = squash(f['quote'])[:90]
        if f['weight'] != 'central' or f['uid'] in FULL or s in seen: continue
        seen.add(s); rows.append(f"[{f['id']}] {f.get('when') or 'undated'} · {f['title'][:80]}, p. {f.get('page')}" + (f" ({f['voice']} {f.get('whose') or ''})" if f.get('voice') not in ('own', None) else '') + f"\n“{re.sub(chr(10), ' ', f['quote'])}”")
    docs = {'reconstruction': (P / 'page.txt').read_text(encoding='utf-8'), 'passages': '\n\n'.join(rows)} | full
    print({k: len(v) for k, v in docs.items()}, 'total', sum(map(len, docs.values())), flush=True)
    keys = {'genealogical': 'genealogical_reading', 'logical': 'logical_reading', 'dialectical': 'dialectical_reading'}
    writing = rc.blocks()['writing'].format(words='1,800 to 2,500')
    def arm(a):
        if a == 'plain': return opus(P / a / 'final.md', PLAIN, f'{PCTX}{rc.RULE}{rc.source_text(docs)}\n\n{writing}')
        return engine(P / a, keys[a], docs, PCTX)
    each(arm, [*keys, 'plain'], 4)
    essays = {a: P / a / 'final.md' for a in [*keys, 'plain']} | {f'{a}_draft': P / a / '1_draft.md' for a in keys}
    missing = [a for a, p in essays.items() if not p.exists()]
    if missing: raise SystemExit(f'no judging before every essay is there: {missing}')
    each(lambda a: opus(P / 'lists' / f'{a}.json', 'You are exact.', LIST + essays[a].read_text(encoding='utf-8'), 'low'), essays)
    claims = [dict(arm=a, **x) for a in essays for x in js((P / 'lists' / f'{a}.json').read_text(encoding='utf-8'))['findings']]
    random.Random(1223).shuffle(claims)
    for i, c in enumerate(claims, 1): c['id'] = f'C{i}'
    (P / 'claims.json').write_text(json.dumps(claims, ensure_ascii=False, indent=1), encoding='utf-8'); print(len(claims), 'claims from', len(essays), 'essays', flush=True)
    half = [claims[::2], claims[1::2]]; src = rc.source_text(docs)
    def judge(j):
        who, h = j; part = half[h]; body = '\n\n'.join(f"{c['id']}. {c['claim']}\nRests on: {' / '.join(c.get('quotes') or [])}" for c in part)
        return (astra if who == 'astra' else opus)(P / f'judged_{who}_{h}.json', 'You are a demanding scholarly critic. You check claims about texts against the texts.', f'{src}\n\n{JUDGE.format(n=len(part))}\n\nTHE CLAIMS\n\n{body}')
    each(judge, [(w, h) for w in ('astra', 'opus') for h in (0, 1)], 4)


if __name__ == '__main__': {'varoufakis': varoufakis, 'pillar': pillar}[sys.argv[1]]()
