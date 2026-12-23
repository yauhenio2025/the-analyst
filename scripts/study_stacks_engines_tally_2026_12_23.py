"""The pillar trial's claims with both judges' verdicts, by arm; and the list that both let through."""
import json, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import study_stacks_engines_2026_12_23 as s
C = json.loads((s.P / 'claims.json').read_text()); J = {w: {v['id']: v for h in (0, 1) for v in s.js((s.P / f'judged_{w}_{h}.json').read_text())['verdicts']} for w in ('astra', 'opus')}
good = lambda v: v['novelty'] in ('new', 'sharper') and v['truth'] in ('holds', 'narrower') and int(v['weight']) >= 2
full = s.squash(' '.join(p.read_text() for p in (s.P / 'lane/texts').glob('*.txt')) + (s.P / 'lane/findings.json').read_text().encode().decode('unicode_escape', 'ignore') + json.dumps(json.loads((s.P / 'lane/findings.json').read_text()), ensure_ascii=False).replace('\\n', ' ').replace('\\"', '"'))
print(f"{'arm':20}claims  quotes held | " + ' | '.join(f'{w}: there sharper new · fails · weight≥2 & true & not there' for w in J) + ' | both')
for a in ('plain', 'genealogical_draft', 'genealogical', 'logical_draft', 'logical', 'dialectical_draft', 'dialectical'):
    c = [x for x in C if x['arm'] == a]; q = [y for x in c for y in x.get('quotes') or []]; row = f"{a:20}{len(c):3}  {sum(s.held(y, full) for y in q)}/{len(q)}"
    for w in J:
        v = [J[w][x['id']] for x in c]; n = collections.Counter(y['novelty'] for y in v); row += f" | {n['there']} {n['sharper']} {n['new']} · {sum(y['truth'] == 'fails' for y in v)} · {sum(map(good, v))} (mean {sum(int(y['weight']) for y in v) / len(v):.2f})"
    print(row + f" | {sum(good(J['astra'][x['id']]) and good(J['opus'][x['id']]) for x in c)}")
keep = [x | {'verdicts': {w: J[w][x['id']] for w in J}} for x in C if all(good(J[w][x['id']]) for w in J)]
(s.P / 'surviving.json').write_text(json.dumps(keep, ensure_ascii=False, indent=1)); print(len(keep), 'pass both judges')
for x in keep:
    print('\n', x['id'], x['arm'], x.get('props'), x['claim']); [print('    ', w, J[w][x['id']]['novelty'], J[w][x['id']]['truth'], J[w][x['id']]['weight'], '|', J[w][x['id']]['changes'][:260]) for w in J]
