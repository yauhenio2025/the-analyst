"""After study_stacks_engines_2026_12_23.py: every quotation of the two memos looked up on its cited page, and a blind comparison in both orders by both models."""
import re, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import study_stacks_engines_2026_12_23 as s
T = {p.stem: p.read_text(encoding='utf-8') for p in (s.V / 'texts').glob('*.txt')}
PAGES = {k: {int(m): s.squash(b) for m, b in re.findall(r'\[PDF p\. (\d+)\]\n(.*?)(?=\n\[PDF p\. \d+\]\n|\Z)', t, re.S)} for k, t in T.items()}
NAME = [('Global Minotaur', 'minotaur_2011'), ('Weak Suffer', 'weak_suffer_2016'), ('Daughter', 'daughter_2017'), ('Adults', 'adults_2017'), ('Future of Capitalism', 'munk_2019'), ('Another Now', 'another_now_2020'),
        ('Indeterminacy', 'indeterminacy_2014'), ('Foundations', 'foundations_1998'), ('Game Theory', 'game_theory_2003'), ('Europe after', 'europe_after_2015'), ('Technofeudalism', 'technofeudalism_2023')]
MEMOS = {'one_shot': s.V / 'one_shot.md', 'engine': s.V / 'engine/final.md', 'engine_draft': s.V / 'engine/1_draft.md'}
def quotes(memo):
    t = memo.replace('“', '"').replace('”', '"'); q = [(m.group(1), m.end()) for m in re.finditer(r'"([^"]{1,600})"', t)]; ok = wrong = lost = 0; bad = []
    for text, end in q:
        if len(text) < 6: continue
        cite = re.search(r'\(([^()]*?),? pp?\. ?(\d+)(?:[–-](\d+))?', t[end:end + 700]); bits = [x for x in (s.squash(y) for y in re.split(r'…|\.\.\.|\[[^\]]*\]', text)) if len(x) > 5]
        if not cite or not bits: continue
        k = next((v for n, v in NAME if n.lower() in cite.group(1).lower()), None)
        if not k: continue
        n = int(cite.group(2)); near = ''.join(PAGES[k].get(i, '') for i in range(n - 1, n + 4)); whole = ''.join(PAGES[k][i] for i in sorted(PAGES[k]))
        if all(b in near for b in bits): ok += 1
        elif all(b in whole for b in bits): wrong += 1; bad.append(('page', k, n, text[:90]))
        else:
            where = [v for v in T if all(b in s.squash(re.sub(r'\[PDF p\. \d+\]', '', T[v])) for b in bits)]; lost += not where; wrong += bool(where); bad.append((f'elsewhere: {where}' if where else 'NOT FOUND', k, n, text[:110]))
    return ok, wrong, lost, bad
for a, p in MEMOS.items():
    ok, w, l, bad = quotes(p.read_text(encoding='utf-8')); print(a, 'on the cited page', ok, '| another page or work', w, '| not found', l); [print('   ', b) for b in bad]
ASKJ = """A historian of ideas asked: where does the argument of Yanis Varoufakis's Technofeudalism (2023) come from in his earlier work? Two memos, A and B, answer, by different writers. The 2023 book is above. Judge which serves the question better.
Judge: (1) origins actually shown, with date and job, that a reader who knows the books would not have; (2) whether it explains what had to change or be given up; (3) accuracy and restraint of the inferences; (4) whether one could write from it. Length, polish and number of citations count for nothing.
Answer with one JSON object: {"winner": "A"|"B"|"tie", "margin": "slight"|"clear", "best_only_in_A": "...", "best_only_in_B": "...", "weakest_inference_A": "...", "weakest_inference_B": "...", "reason": "three sentences"}"""
def judge(j):
    who, a, b = j; m = {x: MEMOS[x].read_text(encoding='utf-8') for x in (a, b)}
    v = s.js((s.astra if who == 'astra' else s.opus)(s.V / f'judged_{who}_{a}__{b}.json', 'You are a demanding intellectual historian.', f"<document>\n{T['technofeudalism_2023']}\n</document>\n\n{ASKJ}\n\nMEMO A\n\n{m[a]}\n\n=====\n\nMEMO B\n\n{m[b]}"))
    print(who, '|', 'winner', {'A': a, 'B': b}.get(v['winner'], 'tie'), v['margin'], '|', json.dumps({k: v[k] for k in v if k not in ('winner', 'margin')}, ensure_ascii=False), flush=True)
s.each(judge, [(w, a, b) for w in ('astra', 'opus') for a, b in (('one_shot', 'engine'), ('engine', 'one_shot'))], 4)
