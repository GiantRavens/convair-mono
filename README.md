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
