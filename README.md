# Convair Mono

```
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║     ______ ____   _   __ _    __ ___     ____ ____                   ║
║    / ____// __ \ / | / /| |  / //   |   /  _// __ \                  ║
║   / /    / / / //  |/ / | | / // /| |   / / / /_/ /                  ║
║  / /___ / /_/ // /|  /  | |/ // ___ | _/ / / _, _/                   ║
║  \____/ \____//_/ |_/   |___//_/  |_|/___//_/ |_|                    ║
║                                                                      ║
╠════════════════════════╦══════════════════╦══════════════════════════╣
║ CONSOLIDATED VULTEE    ║ SCALE   NONE     ║ DWG NO.  CVAC-1943-A     ║
║ AIRCRAFT CORP.         ║ SHEET   1 OF 1   ║ REV      B               ║
╚════════════════════════╩══════════════════╩══════════════════════════╝
```

A fixed-width terminal face built from **Routed Gothic** — the single-stroke
gothic lettering found on mid-century technical drawings, engraved office signs,
and avionics panels. Built for terminal use: full Box Drawing and Block
Elements coverage drawn at the text stroke weight, four faces on one cell.

Named for **Convair** — Consolidated Vultee Aircraft — where my Granddad worked.
Convair was an engineer's haven, and this font (and the matching terminal
profiles in [retro-terminals](https://github.com/GiantRavens/retro-terminals))
are meant to honor the spirit of those drawing boards. The lettering on their
drawings and instrument panels looked exactly like this.

Not affiliated with, endorsed by, or connected to General Dynamics, Seeley
International, or any other holder of the Convair name.

Open **`specimen.html`** in a browser to judge it. All four faces are embedded in
the page, so nothing needs installing first.

> **Status: prototype.** Four faces — Regular, Italic, Bold, Bold Italic.
> Not yet released; see *Release blockers* and *Open questions* below.

---

## Why Routed Gothic converts well

Most revival faces resist monospacing; this one doesn't. It was drawn to be
reproduced consistently by machine, which is exactly what a fixed cell asks for
— and it stays instantly recognisable to anyone who has read an instrument
panel. Two things make the conversion cheap.

**Routed Gothic is a centerline font** so its sources store bare skeletons, and
the upstream build essentially drags a 96-unit circular pen along them at the very end
(`generate-fonts.py:407`, after the width transform at line 387). The shipped
`dist/sfd` files are wireframes — glyph `H` is 26 spline points, not the
hundreds an expanded outline needs.

That ordering is the whole reason this works. In a normal outline font,
squeezing `m` into a narrower cell thins its stems while leaving horizontals
alone, and the letter goes visually anemic. Here every x-axis change happens to
a wireframe and the pen is applied afterward, so **stroke weight is invariant
under condensing.** `build.py` does all its spacing work before the pen, on
purpose.

The second reason is that drafting lettering was drawn to a template grid, so the
widths were already close to fixed. At a 0.6 em cell, **76 of 94 ASCII glyphs
need no change at all.** Only 18 are condensed, the worst being `W` at 0.70,
then `@` 0.72 and `m` 0.81. A face with a 1.1 em `w` would be hopeless.

## What the build changes

| step | why |
|---|---|
| flatten composites | accented glyphs reference bases; respacing them safely requires unlinking first |
| disambiguate `1` and `0` | upstream draws `I`/`1` from **identical outlines**, and `O`/`0` likewise; only the two drafting-correct fixes are applied |
| re-space the skeleton | condense only what overflows the cell, centre the rest |
| apply the pen | everything above is deliberately pre-stroke |
| draw box + block glyphs | 160 glyphs of exact cell geometry, bypassing the pen |
| lock vertical metrics | see below |

The zero remedy already existed upstream: `zeroslash`, `zerodot`, and
`zerobackslash` ship as drawn glyphs in the master, unused. The build promotes
`zeroslash` into the `zero` slot. The `1` gains an angled entry stroke, added as
a **line segment on the skeleton** — not outline surgery. That is the centerline
architecture paying off again.

### Drafting authenticity vs terminal legibility

This was mostly built as a novelty font and is a judgement call between being authentic, or a good terminal font. The font can be built either way
(`--stems`). **`serif` is the default**, because authenticity lost on measurement.

For example, real drafting lettering draws `I`, `l` and `1` as **bare vertical stems** —
which is exactly why upstream gives `I` and `1` identical outlines. Built that
way (`--stems bare`) the letterforms are correct and the *spacing* falls apart,
because a drawing is lettered proportionally and a terminal is not:

| glyph | ink | air per side |
|---|---|---|
| bare `I`, `i` | 112 | **251** |
| bare `l` | 120 | 247 |
| `H` | 536 | 39 |

`I` followed by `H` then carries **290 units of gap** where `HE` carries 75 —
a visible hole in every line containing `Illinois`, `init()`, or `fill(l)`.

This is the reason every monospace face ever cut puts crossbars on `I`, a tail
on `l`, and a foot on `i`: those are not decoration, they are how a narrow
letter fills a fixed cell. Menlo, Consolas and SF Mono all do it. So does this,
sized to reach the narrow-letter cohort (`r` and `t` at 364 ink) rather than to
match a full capital — `I` 350, `i` 316, `l` 304.

Build with `--stems bare` for the drafting-pure letterforms and the gaps that
come with them. `verify.py` detects which mode a font was built in and holds it
to that mode's invariant.

### Nib shape: the drafting/engraver dial

`--nib circular` (default) or `--nib square`. This is the single biggest lever on
the look. **Square was tried and rejected** — see the table below.

The `linecap` argument is **inert** for this font. Every skeleton contour is
*closed*: `I` is not a centerline but a 16-unit-wide **capsule**, a rounded
rectangle whose hemispherical ends are baked into the source as beziers. The pen
never sees a path end, so `"butt"` and `"round"` produce byte-identical outlines.
Rounded terminals are a property of the source geometry, not of the stroke call.

| nib | terminals | weight around `O` | verdict |
|---|---|---|---|
| `circular` | hemispherical — reads as routed/engraved | **10%** variation (mostly sampling noise) | **ships** |
| `square` (96×96) | flat — reads as drafting | **43%** variation (50px at 0°, 71.5px at 60°) | rejected |

A square nib is a *broad* pen, and this source is mostly curves. Judged only on
straight-sided diagonals (`X`, `Z`) the cost looks tolerable at 25–33%; measured
around `O` it is 43% and **continuously varying**, so every round letter loses
its symmetry and a page of text reads as uneven. That is the lesson: for a broad
nib, curves are the test, not diagonals.

Strict drafting lettering (ISO 3098) is monoline *and* flat-terminalled. Getting
both means squaring off the capsule ends in the source, glyph by glyph — not
attempted, and the open route to a genuine drafting look. Box drawing keeps the
circular nib regardless, because a rule must measure exactly 96 across in every
direction to meet the straight rails.

### Two traps in adding anything to a skeleton

Both were caught only by eye, and both are now covered by `verify.py`.

**Read each glyph's own skeleton bounds, never a constant.** The skeleton's cap
sits at y=696 and its baseline at y=40; the 48-unit pen radius is what puts the
*stroked* capital at 744/−8. Hardcoding a cap height of 736 made `I` and `1`
stand 40 units taller than every other capital — subtle enough to pass a glance,
obvious against a ruled cap line.

**The pen turns a small closed contour into an annulus.** The `i`/`j` tittle and
the dots on `.` `:` `;` `!` `?` are small closed contours in the skeleton.
Stroking one produces an outer offset *and* a degenerate inner offset, and the
inner survives `removeOverlap` as a hole punched clean through the dot.

The first fix hunted that artifact afterwards, by size. **That does not hold**:
the sliver measures 32×32 under a circular nib but 80×32 under a square one,
which crowds the 86-unit `%` counter — and `@` owns a counter *smaller* than
either. There is no stable threshold on the output.

On the *input* there is. Sorting every source contour by longest side gives a
clean break: 22 contours at exactly 64 units (precisely the dots), then
`currency` at 80, then the rings — `bullet`, `˚` — at 144, which must stay
rings. So the build lifts the dots out before the pen runs and lays them back
afterwards as solid ink. The artifact class is gone rather than filtered.

**Upstream's kerning survives the conversion, and must not.** A monospace font
kerns zero by definition, and the 23 inherited pairs (−32 to −128: `T`→`,`,
`A`→`V` and friends) were fitted to the *original proportional* widths. A
terminal ignores GPOS entirely, so this hides — but a browser applies it, which
is enough to pull `specimen.html` off the very grid it exists to demonstrate.
The build drops every GPOS lookup.

## Two things that bite, and how they are handled

**Box drawing cannot use the stroke pen.** Its caps are round, so a `─` would
bulge at the cell boundary and leave a gap against its neighbour, and block
elements are solid fills rather than strokes at all. Box geometry is emitted as
exact rectangles instead — but at **96 units, the same weight as the text
stroke**, so borders read as drawn by the same hand. A patched Nerd Font cannot
do this; its box glyphs come from a donor face at an unrelated weight.

Edges also **overhang the cell by 10 units**. Abutting edges show antialiasing
hairlines along every horizontal run; overlapping ones do not.

**Upstream advertised three different cell heights** — `hhea` 1722, `OS/2` typo
1116, `win` 1630. Terminals disagree about which to honour, and box geometry
drawn to one of them tears against the others. All three are pinned to **1120**
(ascent 896, descent −224), chosen to clear the acute accent at 887 and the
deepest descender at −215. Setting these moves `unitsPerEm` to 1120, so the
cell height *equals the em* — a terminal's row pitch and the box geometry end up
being literally the same number.

### Weight — why 96 became the Bold

Measured against the fonts on this machine, upstream's 96-unit stroke is not
heavy at all:

| font | stem | % of em |
|---|---|---|
| Menlo | 39 | 9.8% |
| Hack | 39 | 9.8% |
| Departure Mono, FiraCode | 36 | 9.0% |
| **Convair Mono at 96** | 40 | **10.0%** |
| **Convair Mono at 68** | 30 | **7.5%** |
| SF Mono | 27 | 6.8% |
| IBM 3270 | 23 | 5.8% |

At 96 it has the same stem as Menlo — and still *reads* heavier than Menlo,
because a monoline face never optically thins at curves, diagonals or joins the
way a modulated one does, and round terminals add ink at every stroke end. Same
stem, more total ink.

So the family is cut at **68 for Regular and 96 for Bold** — a 1.41x stem ratio,
the conventional relationship. `--weight N` builds any other. Everything
downstream follows automatically: box rules are drawn at the stroke weight, the
heavy box set keeps upstream's 184:96 ratio, and the restored dots scale with
the pen. All four faces share the same 614 cell and 1120 line, so mixing them
in one terminal never disturbs the grid.

### Holding the envelope across weights

Ink width is skeleton + pen, so a lighter pen makes every glyph narrower inside
an unchanged cell. Measured at weight 68, every letter came out **exactly 28
units (96 − 68) slimmer** than at 96 — H 536→508, n 404→376, o 464→436 — and
mean air per side went 70 → 80. The face spaced loose and looked underset; the
weight change had silently become a spacing change.

A type family keeps its weights on one rhythm, so the build gives the skeleton
back whatever the pen gives up, scaling x by `(cw + 96 − stroke) / cw`. All four
faces now share an outer envelope as well as an advance: every letter measures
identically in Regular and Bold, mean air 70 in both.

The factor is capped at 1.25. A bar or a period has a skeleton far smaller than
the delta, and exact compensation would fatten it to bold width — the one place
a lighter weight genuinely *should* read lighter. Real letters land at 1.06–1.13
and never reach the cap.

### Italic — the drafting-board slant

`--slant 22.5` builds `ConvairMono-Italic.ttf`. Upstream calls 22.5° the
drafting standard and also ships a Half Italic at 11.25° for when that is too
much; both build from the same flag.

Two orderings carry the whole result:

**Slant after respacing, not before.** Skewing widens a glyph's bounding box by
`tan(angle) × height` — 272 units at 22.5° on a capital. Slant first and the
respacer reads that as overflow and crushes every letter to fit. Slant after and
the upright proportions are already settled, so the lean simply overhangs the
cell — which is what a monospaced italic is *supposed* to do. Ink may cross the
cell edge freely; only the advance has to stay put. Measured overhang peaks at
97 units, about 16% of the cell.

**Slant before the pen.** A circular nib sweeping a skewed skeleton keeps every
stroke at its full 96 units. Skewing the finished outline instead stretches it
along one axis and thins the stems — exactly why algorithmic obliques look
wrong.

Box drawing is generated after the slant and stays upright, because a leaning
rule cannot meet its neighbour above or below; `verify.py` asserts it. And
because bounding boxes are meaningless for slanted glyphs — italic `I` measures
622 units for what is really a 358-unit letter — every width check in
`verify.py` measures **de-skewed**, reading the angle from `post.italicAngle`.

## Build

Needs FontForge (`brew install fontforge`) and the Routed Gothic source, which
is **not** vendored here:

```bash
git clone https://github.com/dse/routed-gothic ~/src/routed-gothic
make                       # build all four, self-test, refresh the specimen

# or drive build.py directly:
fontforge -script build.py                                       # -> Regular
fontforge -script build.py --slant 22.5                          # -> Italic
fontforge -script build.py --weight 96 --bold                    # -> Bold
fontforge -script build.py --weight 96 --bold --slant 22.5       # -> BoldItalic
fontforge -script build.py --slant 11.25 --out /tmp/half.ttf     # half italic
fontforge -script build.py --stems bare --out /tmp/bare.ttf      # drafting-pure
fontforge -script build.py --nib square  --out /tmp/sq.ttf       # rejected look
python3 verify.py                 # needs fonttools
python3 make-specimen.py          # regenerate specimen.html
```

`build.py` defaults `--source` to `~/Desktop/routed-gothic-master/...`; the
Makefile defaults it to `~/src/routed-gothic/...`. Override either with
`SRC=<path>`. Built faces land in `fonts/`.

### verify.py

A self-test over the invariants that actually break terminals — every check
corresponds to a bug hit during development, not a hypothetical:

```
PASS  monospace                  one advance for every glyph
PASS  vertical metrics agree     hhea = typo = win
PASS  cell height == em          row pitch and box geometry are one number
PASS  USE_TYPO_METRICS set
PASS  panose says monospaced
PASS  coverage Box Drawing       128/128
PASS  coverage Block Elements    32/32
PASS  coverage ASCII / Latin-1   95/95, 96/96
PASS  I/1, l/1, O/0, |/I differ  the distinctions actually claimed
PASS  I, l, i fill their cell    narrow letters must not leave holes
PASS  no kerning survives        a monospace font kerns zero by definition
PASS  box drawing stays upright  even in the italic, or borders shear
PASS  box rules match the pen    borders drawn by the same hand, at any weight
PASS  I/1 align to the cap line  added strokes must not overshoot
PASS  I/1 stay narrow            and must not crowd the cell
PASS  i j . : ! ? dots solid     no pinhole from the stroked annulus
PASS  o e a 0 % @ 8 keep counters the sliver rule must not overreach
PASS  full block covers the cell no gridlines through banner art
```

The monospace check earned its keep immediately: FontForge's
`glyphPen(replace=True)` silently resets the advance, which left 153 box glyphs
at the wrong width in an early build.

## Install

```bash
cp fonts/ConvairMono-{Regular,Italic,Bold,BoldItalic}.ttf ~/Library/Fonts/
```

Ghostty:

```
font-family = Convair Mono
font-size = 14
adjust-cell-height = 0%
```

Box drawing tiles only when the terminal uses the font's own cell height — any
added line spacing reintroduces the gaps the locked metrics exist to remove.

## Coverage, and what is deliberately absent

| range | status |
|---|---|
| ASCII, Latin-1 Supplement | complete |
| Latin Extended-A | 85/128 (inherited from upstream) |
| Box Drawing U+2500–257F | **128/128** |
| Block Elements U+2580–259F | **32/32** |
| Powerline U+E0A0–E0D4 | none — see below |
| Nerd Font PUA | none — see below |
| Braille U+2800–28FF | none |
| Greek, Cyrillic | none (absent upstream) |

**No Nerd Font patch, on purpose.** A config audit found the demand is much
smaller than the usual assumption: the Starship prompt in this repo's dotfiles
renders exactly four non-ASCII codepoints — `╭` `╰` `─` and a `🌱` that comes
from the system *colour emoji* font, never from the mono face. The installed
TUIs (`htop`, `ranger`, `tmux`, `nvim`) are all classic box-drawers. The tools
that genuinely need icon glyphs — `eza --icons`, `lsd`, `lazygit`, `btop`,
`yazi` — are not in use.

If that changes, patch with the upstream
[nerd-fonts](https://github.com/ryanoasis/nerd-fonts) patcher rather than
hand-drawing icons; but keep the patched cell width at 614 or box drawing will
shear.

## Release blockers

- **Name — checked, clear.** USPTO holds two CONVAIR marks. The aerospace one
  (reg. 0511937, *Airplanes*, registered 1949) is **dead** — cancelled under §8
  and expired 6 Feb 2010, so General Dynamics let it lapse. The only live mark
  (reg. 1555654, renewed 2019) covers *evaporative air coolers* — Class 11,
  operated as an HVAC brand by Seeley International, unrelated to aviation and
  unrelated to type. A typeface sits in Class 9, so there is no overlap in goods
  and no plausible confusion. No existing typeface uses the name either. An
  earlier working name, "Drafting Mono", was abandoned because it collides with
  [Drafting* Mono](https://github.com/indestructible-type/Drafting) by Owen Earl.
- **Unproven at small sizes on low-DPI.** Regular is unhinted monoline at 7.5%
  of the em. Needs real use before it is offered to anyone else.
- **Coverage is Latin-only.** Latin Ext-A is 85/128; no Greek, no Cyrillic, no
  Braille. Fine for a terminal, but it must be stated plainly.
- **No hinting** (`fpgm`/`prep` absent). Acceptable for a terminal face on
  modern rasterisers; worth naming.
- **Self-intersecting contours** in 339 glyphs, inherited from upstream's stroke
  expansion — upstream fails the same `fontlint` check, plus two more this build
  does not. Not introduced here, but it would show in any foundry QA.

Done: `OFL.txt` ships alongside; name IDs 0/9/11/13/14 carry copyright, designer,
vendor, licence and licence URL; `fsType` is 0 (installable); all four faces pass
`verify.py`; the winding-direction and shade-pattern defects `fontlint` found are
fixed.

## Open questions

- **Weight at small sizes.** Regular is now monoline at 68/1120 — 7.5% of the
  em, unhinted, and *lighter than the 96 that was tested and liked*. That trade
  is the open risk: it should read cleaner at 14px and up, and may go spidery
  below ~13px on a low-DPI display where 96 held. The 11px block in
  `specimen.html` exists to settle it; `--weight 76` splits the difference.
- **The name.** Provisional. OFL forbids "Routed Gothic" on a derivative.

## Licence

`LICENSE` and `OFL.txt` are the same text. The OFL FAQ asks font packages to
ship the licence as `OFL.txt`; GitHub's detector only looks for `LICENSE`. Both
are present so neither convention loses. Keep the header canonical — copyright
lines straight into the licence text — or GitHub's licensee stops recognising it
as OFL-1.1 and the repo shows no licence at all.

**Convair Mono reserves no font name of its own.** Routed Gothic's RFN is
inherited and respected; adding another would only restrict the next person.
Name your derivative whatever you like.


Routed Gothic is © Darren Embry, [SIL Open Font License
1.1](https://openfontlicense.org/). Convair Mono is a Modified Version under
that licence and is released under it. "Routed Gothic" is a **Reserved Font
Name** and is deliberately not used by this derivative.

Upstream: <https://webonastick.com/fonts/routed-gothic/> ·
<https://github.com/dse/routed-gothic>
