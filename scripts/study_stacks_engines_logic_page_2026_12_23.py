"""The logical reading of Markus on planning: every quotation looked up in the lane's texts and passages, then the memo as a page."""
import glob, html, pathlib, re, unicodedata
D = pathlib.Path('/home/evgeny/projects/the-analyst/data/study/stacks_engines_2026_12_23'); P = D / 'pillar'
memo = (P / 'logical/final.md').read_text(encoding='utf-8'); title, body = memo.split('\n', 1)
def flat(t):
    t = unicodedata.normalize('NFKC', t.replace('\\n', ' ')); t = re.sub(r'[¬\u00ad]\s*|-\s*\n\s*', '', t); return re.sub(r'[^a-z0-9]+', '', t.lower())
hay = {f: flat(pathlib.Path(f).read_text(encoding='utf-8', errors='ignore')) for f in glob.glob(str(P / 'lane/texts/**/*'), recursive=True) + [str(P / 'lane/findings.json'), str(P / 'lane/whole_findings.json'), str(P / 'page.txt')] if pathlib.Path(f).is_file()}
quotes = [q for q in re.findall(r'"([^"]+)"', body)]
miss = [q for q in quotes if not any(flat(q) in h for h in hay.values())]
print(len(hay), 'files;', len(quotes), 'quotations;', len(miss), 'not found verbatim:', miss)
src = (D / 'varoufakis/page/index.html').read_text(encoding='utf-8'); css = src[src.index('<link rel="stylesheet"'):src.index('</head>')]
def inline(t):
    t = html.escape(t, quote=False); t = re.sub(r'\*(.+?)\*', r'<i>\1</i>', t)
    t = re.sub(r'(^|[\s(\[—])"', r'\1“', t).replace('"', '”'); return re.sub(r"(^|[\s(\[“])'", r'\1‘', t).replace("'", '’')
out, heads = [], []
for b in re.split(r'\n\s*\n', body.strip()):
    if b.startswith('## '): i = re.sub(r'\W+', '-', b[3:].lower()).strip('-'); heads.append((i, b[3:])); out.append(f'<h2 id="{i}">{inline(b[3:])}</h2>')
    else: out.append(f'<p>{inline(b)}</p>')
ROWS = [('P6', 'Counting costs gives the board power over ends', 'The circle of costs and quantities does not show this. The power comes from choosing which alternatives to present.'),
        ('P7', 'The apparatus maximizes the means it controls', 'Hoarding defeats that aim. Shutting out any independent power explains more.'),
        ('P5', 'Labour time cannot rank plans', 'A mere change of unit changes no ranking. What is missing is a common valuation.'),
        ('P10, P12', 'Offices inflate claims; citizens should propose rivals', 'Divided responsibility inflates claims without a dictatorship, so associations inherit the problem.'),
        ('P1, P17', 'Workers lack control over “employment”', 'He means the employment of the surplus. Job security is a separate matter.'),
        ('P13', 'The market is the only known corrector', 'Known so far. Profit under a plan’s terms cannot judge the plan.')]
table = '<div class="scroll"><table style="min-width:620px;font-size:15px"><thead><tr><th></th><th>The pillar says</th><th>The reading answers</th></tr></thead><tbody>' + ''.join(f'<tr><th style="width:11%">{a}</th><td class="on" style="width:36%">{b}</td><td class="now" style="width:53%">{c}</td></tr>' for a, b, c in ROWS) + '</tbody></table></div>'
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Márkus on planning, tested</title>
<meta name="claude:search" content="A critical essay testing the arguments in György Márkus's critique of Soviet planning and what they leave for democratic planning to answer. Opens with a table of six claims and the reading's answers, then the essay and notes on its limits.">
<meta name="viewport" content="width=device-width,initial-scale=1">{css}</head><body><header><h1>{inline(title.lstrip('# '))}</h1>
<p class="lead">Six claims in the Stacks pillar “Márkus on planning”, and what a reading of their logic says back.</p>{table}</header>
<main><nav>{''.join(f'<a href="#{i}">{inline(h)}</a>' for i, h in heads)}<a href="#limits">Limits</a></nav><article>{chr(10).join(out)}</article>
<section class="two"><div id="limits"><h2>Limits</h2><ul><li>The criticisms are the reader’s inferences from Márkus’s texts. Where an argument is his, the essay says so.</li><li>It read the pillar, its passages and four of his essays in full, not everything he wrote. “I find no device for this” covers only those.</li><li>Quotations carry years, not page numbers. P-numbers refer to the propositions in Stacks.</li></ul></div>
<div><h2>How it fared</h2><p>Two models judged its 12 main findings without knowing where they came from. Both passed 7 as true, missing from the pillar and enough to change a proposition. A plain prompt on the same material had 4 of 12 pass.</p></div></section></main>
<footer>Written by the logical reading engine: Claude Opus 5.6, with Astra 6.3 as second reader. 23 December 2026.</footer></body></html>'''
(P / 'page/index.html').write_text(page, encoding='utf-8')
