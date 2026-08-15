#!/usr/bin/env python3
"""
make-specimen.py — build a self-contained specimen page for Convair Mono.

The font is inlined as base64 woff2 so the page works with no install and no
network, the same way the repo's profile gallery embeds its OFL fonts.

    python3 make-specimen.py            # -> specimen.html
"""
import base64, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT   = os.path.join(HERE, "specimen.html")

def embed(stem, required=True):
    ttf   = os.path.join(HERE, "fonts", stem + ".ttf")
    woff2 = os.path.join(HERE, "fonts", stem + ".woff2")
    if not os.path.exists(ttf):
        if required:
            sys.exit("build the font first:  fontforge -script build.py")
        return None
    if not os.path.exists(woff2) or os.path.getmtime(woff2) < os.path.getmtime(ttf):
        if subprocess.call(["woff2_compress", ttf]) != 0:
            sys.exit("woff2_compress failed (brew install woff2)")
    return base64.b64encode(open(woff2, "rb").read()).decode()

b64  = embed("ConvairMono-Regular")
b64i = embed("ConvairMono-Italic", required=False)
b64b = embed("ConvairMono-Bold", required=False)
b64bi = embed("ConvairMono-BoldItalic", required=False)

# Rows are written as literal terminal output so the page shows the font doing
# the job, not a marketing lockup.
BOXES = """\
┌────────────────────────────┬──────────────────────┐
│ hop   rtt_p50    rtt_p99   │ ▁▂▃▄▅▆▇█  sparkline  │
├────────────────────────────┼──────────────────────┤
│  1     2.1ms       22ms    │ ░▒▓█      shades     │
│  2    11.4ms      241ms    │ ▖▗▘▝▚▞▙▟  quadrants  │
│  3    11.9ms      238ms    │ ▏▎▍▌▋▊▉█  eighths    │
└────────────────────────────┴──────────────────────┘"""

DOUBLE = """\
╔══════════════╦══════════════╗   ┏━━━━━━━━━━━━━━┓
║   double     ║   ruled      ║   ┃  heavy rule  ┃
╠══════════════╬══════════════╣   ┣━━━━━━━━━━━━━━┫
║   tiles      ║   seamless   ║   ┃  also tiles  ┃
╚══════════════╩══════════════╝   ┗━━━━━━━━━━━━━━┛"""

MISC = """\
╭──────────────────────────╮   ┈┈┈ ┄┄┄ ╌╌╌  dashed
│  rounded arcs, as your   │   ╱╲╳          diagonals
│  starship prompt uses    │   ╴╵╶╷ ╸╹╺╻    stubs
╰──────────────────────────╯   ┠─╂─┨ ┝━┿━┥  mixed weight"""

PROMPT = """\
╭─ Mjolnir  retro-terminals on  main [!]
╰─ $ fontforge -script build.py && python3 verify.py
   PASS  monospace                 PASS  coverage Box Drawing 128/128
   PASS  vertical metrics agree    PASS  coverage Block Elements 32/32
   PASS  cell height == em         PASS  'I' and '1' differ"""

CODE = """\
  1  def resolve(hop: int, rtt: float) -> str:
  2      if rtt > 241.0 and hop <= 3:
  3          return 'ISP'          # p99 blowout, not DNS
  4      d = {'a': [1, 2], 'b': (3.5, None)}
  5      x |= 0xFF & ~mask << 2    /* 10101 vs lOlOl */
  6      $ git log --oneline | head -5"""

GAUNTLET = "Il1| O0Q 5S 2Z 8B rn/m ,;:. '\"`"

HTML = """<!doctype html>
<meta charset="utf-8">
<title>Convair Mono — specimen</title>
<style>
@font-face {{
  font-family: "Convair Mono";
  src: url(data:font/woff2;base64,{b64}) format("woff2");
  font-weight: normal; font-style: normal; font-display: block;
}}
{italicface}
:root {{
  --bg:#0d0f12; --panel:#14171c; --edge:#242a32;
  --fg:#d8dfe7; --dim:#7d8896; --acc:#7ec8e3; --ok:#8cce8c; --warn:#e6967a;
}}
* {{ box-sizing: border-box; }}
body {{
  margin:0; padding:40px 28px 72px; background:var(--bg); color:var(--fg);
  font-family:"Convair Mono", ui-monospace, Menlo, monospace;
  -webkit-font-smoothing:antialiased;
}}
.wrap {{ max-width:1000px; margin:0 auto; }}
h1 {{ font-size:30px; font-weight:normal; color:var(--acc); margin:0 0 6px; letter-spacing:.02em; }}
.sub {{ color:var(--dim); font-size:14px; margin:0 0 34px; line-height:1.6; }}
h2 {{
  font-size:12px; font-weight:normal; color:var(--dim); margin:38px 0 12px;
  letter-spacing:.18em; text-transform:uppercase;
}}
pre {{
  background:var(--panel); border:1px solid var(--edge); border-radius:5px;
  padding:18px 20px; margin:0 0 14px; overflow-x:auto;
  line-height:1.0;               /* box drawing tiles only at line-height 1 */
  font-size:17px;
}}
pre.text {{ line-height:1.45; }}
pre.ok  {{ color:var(--ok); }}
pre.warn{{ color:var(--warn); }}
.sizes p {{ margin:0 0 4px; color:var(--dim); font-size:11px; letter-spacing:.14em; }}
.big {{ font-size:40px; line-height:1.3; margin:0 0 10px; }}
.note {{
  color:var(--dim); font-size:13px; line-height:1.7; border-left:2px solid var(--edge);
  padding-left:14px; margin:14px 0 0;
}}
table {{ border-collapse:collapse; font-size:13px; width:100%; }}
td, th {{ border-bottom:1px solid var(--edge); padding:7px 10px; text-align:left; }}
th {{ color:var(--dim); font-weight:normal; }}
</style>
<div class="wrap">

<h1>Convair Mono</h1>
<p class="sub">
Routed Gothic re-spaced to a fixed cell, with Box Drawing and Block Elements
drawn to match.<br>Everything below is set in the font itself — it is
embedded in this page, so nothing needs installing to look at it.
</p>

<h2>Ambiguity gauntlet</h2>
<pre class="text big">{gauntlet}</pre>
<p class="note">
Upstream draws <b>I</b> and <b>1</b> from identical outlines, and <b>O</b> and
<b>0</b> likewise — fine on a drafting sheet, unreadable in a shell. The
zero takes upstream's own <code>zeroslash</code>; the 1 gains a drafting-style
angled entry stroke and no foot. <b>I</b>, <b>l</b> and <b>i</b> carry crossbars,
a tail and a foot — not decoration, but how a narrow letter fills a fixed cell:
a bare stem leaves 251 units of air per side against 39 for <b>H</b>.
</p>

<h2>Character set</h2>
<pre class="text big">ABCDEFGHIJKLMNOPQRSTUVWXYZ
abcdefghijklmnopqrstuvwxyz
0123456789 {{}}[]()&lt;&gt;#@$%&amp;*_=+
!?.,;:'"`~^\\|/-— åéîõü ÅÉÎÕÜ</pre>

<h2>Box drawing — light</h2>
<pre>{boxes}</pre>

<h2>Box drawing — double and heavy</h2>
<pre>{double}</pre>

<h2>Arcs, dashes, diagonals</h2>
<pre>{misc}</pre>

<h2>Prompt and output</h2>
<pre class="ok">{prompt}</pre>

<h2>Code, at three sizes</h2>
<div class="sizes">
<p>17 PX</p><pre class="text">{code}</pre>
<p>13 PX</p><pre class="text" style="font-size:13px">{code}</pre>
<p>11 PX — the size that decides whether a monoline face works for you</p>
<pre class="text" style="font-size:11px">{code}</pre>
</div>
<p class="note">
The stroke is monoline at 96/1120 units — 8.6% of the em, unhinted. That is
the open question this specimen exists to settle: it is comfortable on a retina
display and gets spidery on a low-DPI one. Judge the 11px block.
</p>

<h2>Italic — 22.5&deg;, the drafting-board slant</h2>
{italicblock}

<h2>Metrics</h2>
<table>
<tr><th>property</th><th>value</th><th>why it matters</th></tr>
<tr><td>units per em</td><td>1120</td><td>equals cell height, so row pitch and box geometry are one number</td></tr>
<tr><td>advance</td><td>614 (0.548 em)</td><td>cell aspect; Menlo is 0.514, SF Mono 0.504</td></tr>
<tr><td>ascent / descent</td><td>896 / −224</td><td>clears the acute accent (887) and deepest tail (−215)</td></tr>
<tr><td>stroke weight</td><td>96</td><td>shared by text and box drawing, so borders match the letters</td></tr>
<tr><td>Box Drawing</td><td>128 / 128</td><td>a single gap falls back to another font at another width</td></tr>
<tr><td>Block Elements</td><td>32 / 32</td><td>sparklines, shades, quadrants</td></tr>
</table>

<p class="note" style="margin-top:28px">
Convair Mono is a derivative of <b>Routed Gothic</b> by Darren Embry, used
under the SIL Open Font License 1.1 and released under the same. "Routed
Gothic" is a Reserved Font Name and is deliberately not used here.
</p>

</div>
"""

def face(b, wt, sty):
    return ("""@font-face {
  font-family: "Convair Mono";
  src: url(data:font/woff2;base64,%s) format("woff2");
  font-weight: %s; font-style: %s; font-display: block;
}""" % (b, wt, sty)) if b else ""

ITALIC_FACE = "\n".join(filter(None, [
    face(b64i, "normal", "italic"),
    face(b64b, "bold", "normal"),
    face(b64bi, "bold", "italic")]))

ITALIC_BLOCK = ("""<pre class="text"><span style="font-style:italic">%s</span>
<b>bold  0123456789  Il1| O0  ABCDEFGHIJKLM</b>
<b><i>bold italic  0123456789  Il1| O0</i></b></pre>
<p class="note">The slant is applied to the <b>skeleton</b>, before the pen, so
every stroke keeps its full 96 units. Skewing a finished outline instead would
thin the stems — the reason algorithmic obliques look wrong. Box drawing is
generated afterwards and stays upright, or borders would shear at every row.</p>"""
   % CODE.replace("<", "&lt;")) if b64i else (
   "<p class=\"note\">Not built. Run "
   "<code>fontforge -script build.py --slant 22.5</code>.</p>")

open(OUT, "w").write(HTML.format(b64=b64, gauntlet=GAUNTLET, boxes=BOXES,
                                 double=DOUBLE, misc=MISC, prompt=PROMPT,
                                 code=CODE, italicface=ITALIC_FACE,
                                 italicblock=ITALIC_BLOCK))
print("wrote %s (%.0f KB)" % (OUT, os.path.getsize(OUT) / 1024.0))
