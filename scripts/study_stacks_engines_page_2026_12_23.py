"""The Varoufakis memo as a page: the text goes in from the file untouched; the chart's cells and the notes round it are the desk's."""
import html, pathlib, re
V = pathlib.Path('/home/evgeny/projects/the-analyst/data/study/stacks_engines_2026_12_23/varoufakis')
memo = (V / 'engine/final.md').read_text(encoding='utf-8'); title, body = memo.split('\n', 1)
def inline(t):
    t = html.escape(t, quote=False); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); t = re.sub(r'\*(.+?)\*', r'<i>\1</i>', t)
    t = re.sub(r'(^|[\s(\[—])"', r'\1“', t).replace('"', '”'); t = re.sub(r"(^|[\s(\[“])'", r'\1‘', t).replace("'", '’')
    return re.sub(r'\(([^()]*?p{1,2}\. ?\d[^()]*)\)', r'<cite>(\1)</cite>', t)
out, heads, opened = [], [], False
for b in re.split(r'\n\s*\n', body.strip()):
    if b.startswith('## '):
        i = re.sub(r'\W+', '-', b[3:].lower()).strip('-'); heads.append((i, b[3:])); out.append(f'<h2 id="{i}">{inline(b[3:])}</h2>')
    elif b.startswith('- '): out.append('<ul>' + ''.join(f'<li>{inline(x[2:])}</li>' for x in b.split('\n')) + '</ul>')
    else: out.append(f'<p>{inline(b)}</p>')
YEARS = ['1998', '2011–14', '2016–17', '2019–20', '2023']
ROWS = [('Capitalism has ended', '', 'Killed by the bank rescues; “bankruptocracy” replaces it', '', 'Host too sick to recover from the Technostructure', 'Killed by cloud capital'),
        ('Leaving the market', 'Market rules end at the factory gate', '', '', 'On entering Google, employees “exit the market”', 'On entering Amazon, shoppers exit capitalism'),
        ('Attention', 'Broadcasters capture it to sell it', '', '', 'Facebook’s users are the product sold', 'Search results “are not produced to be sold”'),
        ('Dispossession', 'Without it the steam engine stays a curiosity', '', 'Watt in Egypt: competition made the difference', '', 'Watt again: now plunder made the difference'),
        ('Rent', 'Ricardo’s rentiers; profit is itself “like a rent”', '', '', 'Mill’s landlords grow rich “in their sleep”', 'Cloud rent, sharply opposed to profit'),
        ('The pleasing machine', 'Forbidden to change what we want', '', 'HALPEVAM, still forbidden', 'What if big tech had it?', 'Alexa: the ban is lifted'),
        ('Central bank money', '', 'Achieves “zilch”', 'Pays for share buy-backs', 'Revives the Technostructure', 'Builds cloud capital'),
        ('Unpaid users', '', '', '', 'They add to the firms’ capital; “techno-feudalism”', 'Cloud serfs'),
        ('The cure', '', '', 'A common fund with a stake in every firm', 'One share, one vote; accounts for all', 'The same, against a new disease')]
chart = '<div class="scroll"><table><thead><tr><th></th>' + ''.join(f'<th>{y}</th>' for y in YEARS) + '</tr></thead><tbody>' + ''.join(
    f'<tr><th>{r[0]}</th>' + ''.join(f'<td class="{"on" if c else ""}{" now" if i == 4 else ""}">{c}</td>' for i, c in enumerate(r[1:])) + '</tr>' for r in ROWS) + '</tbody></table></div>'
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Origins of technofeudalism</title>
<meta name="claude:search" content="A scholarly memo tracing where the argument of Technofeudalism comes from in Yanis Varoufakis's earlier books, 1998 to 2020. Opens with a chart of nine ideas by date, then the essay with page references, notes on what to distrust and what was not read.">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap">
<style>:root{{color-scheme:light dark;--bg:light-dark(#fff,#0f1217);--ink:light-dark(#10131a,#eceef2);--soft:light-dark(#596070,#a3abba);--line:light-dark(#d5d9e0,#303743);--red:light-dark(#c1121f,#ff7a80);--blue:light-dark(#0b4f8a,#8cc4f5);--cell:light-dark(#e6eff8,#17293b);--now:light-dark(#c1121f,#a5101b)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}html{{scroll-padding-top:24px}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.62 Literata,Georgia,serif;overflow-x:clip}}
header,main,footer{{max-width:1240px;margin:auto;padding:0 max(5vw,16px)}}header{{padding-top:clamp(28px,5vw,60px)}}h1{{font-size:clamp(34px,5vw,52px);line-height:1.05;margin:0 0 18px;font-weight:600;max-width:24em}}
.lead{{max-width:44em;font-size:18px;margin:0 0 26px}}.scroll{{overflow-x:auto}}table{{border-collapse:separate;border-spacing:3px;width:100%;min-width:860px;font-size:14px;line-height:1.35}}th{{text-align:left;font-weight:600;padding:8px 8px 8px 0;vertical-align:top}}thead th{{color:var(--blue);font-size:17px;padding-left:10px}}
tbody th{{width:15%}}td{{padding:9px 10px;vertical-align:top;width:17%}}td.on{{background:var(--cell)}}td.now{{background:var(--now);color:#fff}}
nav{{display:flex;flex-wrap:wrap;gap:0 22px;padding:8px 0;border-block:1px solid var(--line);margin:34px 0 10px;font-size:15px}}nav a{{padding:7px 0}}a{{color:var(--blue)}}nav a{{text-decoration:none}}
article{{max-width:41em}}h2{{font-size:27px;line-height:1.15;margin:44px 0 12px}}p,ul{{margin:0 0 16px}}ul{{padding-left:1.2em}}li{{margin-bottom:7px}}cite{{font-style:normal;color:var(--soft);font-size:.86em}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:10px 56px;border-top:3px solid var(--red);margin-top:52px;font-size:16px}}.two h2{{margin-top:24px;font-size:23px}}footer{{padding-block:20px 48px;color:var(--soft);font-size:14px}}</style></head><body>
<header><h1>{html.escape(title.lstrip('# '))}</h1><p class="lead">Varoufakis pronounced capitalism dead in 2011, for reasons that had nothing to do with technology. Most of the working parts of <i>Technofeudalism</i> are older still: many are in his 1998 textbook, where they explained how capitalism normally runs.</p>
{chart}</header><main><nav>{''.join(f'<a href="#{i}">{inline(h)}</a>' for i, h in heads)}<a href="#distrust">What to distrust</a></nav><article>{chr(10).join(out)}</article>
<section class="two"><div id="distrust"><h2>What to distrust in this memo</h2><ul>
<li><b>The strike genealogy.</b> The resemblance between the one-day Amazon boycott and his 1980s strike models is real. Nothing shows that one led to the other.</li>
<li><b>Exposition counted as doctrine.</b> “Profit is more like a rent” <cite>(Foundations of Economics, p. 160)</cite> comes while the textbook sets out a Marxian argument. The purchased-labour definition <cite>(p. 240)</cite> comes in a passage on radical critics of Nozick. Neither shows plainly that he held the view and later dropped it.</li>
<li><b>“Capitalism has disappeared.”</b> The 2014 remark is an aside, in a chapter that calls the debate “well outside our paper’s scope” <cite>(Economic Indeterminacy, p. 45)</cite>.</li>
<li><b>Unnamed sources.</b> Smythe, Terranova, Nozick and Marx’s third volume come from the memo writer’s own knowledge. The books do not settle whether he used them.</li></ul></div>
<div><h2>Four more leads</h2><p>These come from a second memo, written from six of the books at once.</p><ul>
<li>In 2011 Apple’s lock-in was already described: leaving iTunes makes the cost of buying a Nokia or Sony “huge” <cite>(Global Minotaur, p. 241)</cite>. That was called Edison’s kind of power. What 2023 adds is the 30 per cent taken from outside developers.</li>
<li>Before it meant platforms, his modern “feudalism” meant the Soviet Union: “industrial feudalism” <cite>(Global Minotaur, p. 33; Another Now, p. 44)</cite>. Rent played no part in it.</li>
<li>In 2011 the mark of feudalism was visible extraction, “a fairly transparent affair” <cite>(Global Minotaur, p. 41)</cite>. Cloud serfs, who work “unwittingly” <cite>(Technofeudalism, p. 82)</cite>, fail that test.</li>
<li><i>Another Now</i> frees markets from capital. <i>Technofeudalism</i> frees capital from markets.</li></ul></div>
<div><h2>What was read</h2><p>Ten earlier books, every page: <i>Foundations of Economics</i>, <i>Game Theory</i>, <i>The Global Minotaur</i>, <i>Economic Indeterminacy</i>, <i>Europe after the Minotaur</i>, <i>And the Weak Suffer What They Must?</i>, <i>Talking to My Daughter</i>, <i>Adults in the Room</i>, the 2019 Munk debate and <i>Another Now</i>. Readers returned 575 passages, and 209 of them went to the writer.</p></div>
<div><h2>What was not</h2><p>His articles and talks of 2018 to 2022, where he says he tested the idea, and <i>Modern Political Economics</i> (2011, with Halevi and Theocarakis), the scholarly companion to <i>The Global Minotaur</i>. Either could move a date earlier. His 2026 essay “The Marxist Case for the Technofeudal Hypothesis” was set aside as later than the book.</p></div></section></main>
<footer>Written by the genealogical reading engine: Claude Opus 5.6 as writer and checker, Astra 6.3 as readers. Every cited quotation from his books was found by script on or beside the page cited. Page numbers are those of the PDF files. 23 December 2026.</footer></body></html>'''
(V / 'page/index.html').write_text(page, encoding='utf-8'); print(len(page), len(heads), 'sections')
