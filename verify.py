#!/usr/bin/env python3
"""
verify.py — self-test for a built Convair Mono.

Checks the invariants that actually break terminals, each of which was a real
bug during the build rather than a hypothetical:

  monospace   every glyph shares one advance. glyphPen(replace=True) silently
              resets the advance, so this caught 153 wrong-width glyphs once.
  metrics     hhea / OS/2 typo / OS/2 win must agree on cell height, or box
              geometry drawn to one of them tears against the others.
  cell        cell height must equal the em, so a terminal's row pitch and the
              box glyph geometry are the same number.
  coverage    Box Drawing and Block Elements must be complete; a single missing
              codepoint falls back to another font at a different cell width.
  ambiguity   I / l / 1 / 0 / O must not share outlines.

    python3 verify.py [font.ttf]           # needs fonttools
"""
import sys, os, hashlib, math

try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.misc.transform import Transform
except ImportError:
    sys.exit("needs fonttools:  uv pip install fonttools")

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "fonts", "ConvairMono-Regular.ttf")

f    = TTFont(path)
cmap = f.getBestCmap()
hmtx = f['hmtx']
os2, hhea, head = f['OS/2'], f['hhea'], f['head']
gs   = f.getGlyphSet()

fails = []

# A bounding box is meaningless for a slanted glyph: 'I' has its crossbars at
# different heights, so the skew pushes them apart and the box reports 622 units
# for what is really a 350-unit letter. Every width test measures DE-SKEWED.
ITALIC = -f['post'].italicAngle              # degrees of right lean; 0 upright
_deskew = Transform(1, 0, -math.tan(math.radians(ITALIC)), 1, 0, 0)

def bounds(ch, upright=True):
    p = BoundsPen(gs)
    gs[cmap[ord(ch)]].draw(TransformPen(p, _deskew) if (upright and ITALIC) else p)
    return p.bounds
def check(ok, label, detail=""):
    print("  %s  %s%s" % ("PASS" if ok else "FAIL", label,
                          ("  -- " + detail) if detail else ""))
    if not ok: fails.append(label)

print("Convair Mono self-test: %s" % os.path.basename(path))
print("  unitsPerEm %d   glyphs %d   italic %.4g deg"
      % (head.unitsPerEm, f['maxp'].numGlyphs, ITALIC))

# .null and .notdef are specified zero-advance; everything else must match
EXEMPT = {".null", ".notdef", "nonmarkingreturn"}
widths = {hmtx[n][0] for n in f.getGlyphOrder() if n not in EXEMPT}
check(len(widths) == 1, "monospace", "advances present: %s" % sorted(widths))

cells = (hhea.ascent - hhea.descent + hhea.lineGap,
         os2.sTypoAscender - os2.sTypoDescender + os2.sTypoLineGap,
         os2.usWinAscent + os2.usWinDescent)
check(len(set(cells)) == 1, "vertical metrics agree",
      "hhea=%d typo=%d win=%d" % cells)
check(cells[0] == head.unitsPerEm, "cell height == em",
      "cell %d vs em %d" % (cells[0], head.unitsPerEm))
check(bool(os2.fsSelection & (1 << 7)), "USE_TYPO_METRICS set")
check(os2.panose.bProportion == 9, "panose says monospaced",
      "bProportion=%d" % os2.panose.bProportion)

for label, lo, hi in (("Box Drawing", 0x2500, 0x257F),
                      ("Block Elements", 0x2580, 0x259F),
                      ("ASCII", 0x20, 0x7E),
                      ("Latin-1 Supplement", 0xA0, 0xFF)):
    have = sum(1 for c in range(lo, hi + 1) if c in cmap)
    check(have == hi - lo + 1, "coverage %s" % label,
          "%d/%d" % (have, hi - lo + 1))

def sig(ch):
    cp = ord(ch)
    if cp not in cmap: return None
    p = RecordingPen(); gs[cmap[cp]].draw(p)
    return hashlib.md5(repr(p.value).encode()).hexdigest()[:10]

# Drafting lettering draws I, l and 1 as bare stems, so the distinctions this
# font can honestly claim are only the two that are themselves drafting-correct:
# the slashed zero and the angled entry stroke on 1.
for a, b in (("I", "1"), ("l", "1"), ("O", "0"), ("|", "I")):
    sa, sb = sig(a), sig(b)
    check(sa != sb, "%r and %r differ" % (a, b), "both %s" % sa if sa == sb else "")

# The narrow letters are the whole I/l argument, and the font can be built
# either way (--stems). Detect which, then hold it to that mode's invariant.
#
#   bare   drafting-authentic, and 'I' and 'l' become indistinguishable. In a
#          FIXED CELL it also leaves a hole: 112 ink in a 614 cell is 251 units
#          of air per side against 39 for 'H', so 'IH' carries 290 units of gap.
#   serif  what every monospace face does, because crossbars and tails are how
#          a narrow letter fills its cell. Must reach the narrow-letter cohort
#          without swelling toward a full capital.
ADV = sorted(widths)[0]
iw, lw, dotiw = [bounds(c)[2] - bounds(c)[0] for c in ("I", "l", "i")]
Hw = bounds("H")[2] - bounds("H")[0]
bare = iw < 0.25 * ADV

if bare:
    check(abs(iw - lw) < 0.05 * ADV, "'I' and 'l' are bare stems by design",
          "ink %d and %d in a %d cell" % (iw, lw, ADV))
else:
    for ch, w in (("I", iw), ("l", lw), ("i", dotiw)):
        check(0.40 * ADV < w < 0.75 * Hw, "%r fills its cell without crowding" % ch,
              "ink %d; wants %d..%d" % (w, 0.40 * ADV, 0.75 * Hw))

# A monospace font kerns zero by definition, and upstream's 23 pairs were fitted
# to the original proportional widths. Terminals ignore GPOS; browsers do not.
gpos = f['GPOS'].table if 'GPOS' in f else None
check(gpos is None or not gpos.LookupList or not gpos.LookupList.Lookup,
      "no kerning survives",
      "%d GPOS lookups" % (len(gpos.LookupList.Lookup) if gpos and gpos.LookupList else 0))

# Added serifs must not overshoot the cap line. Hardcoding a cap of 736 instead
# of reading each glyph's own skeleton bounds (cap 696, baseline 40, pen radius
# 48) made I and 1 stand 40 units taller than every other capital.
ref = bounds("H")
for ch in "ITL1":
    b = bounds(ch)
    check(b[1] == ref[1] and b[3] == ref[3], "%r aligns to cap and baseline" % ch,
          "y[%d,%d] vs H y[%d,%d]" % (b[1], b[3], ref[1], ref[3]))

# ...nor crowd the cell. Serifed I and 1 should stay clearly inside a full cap.
for ch in "I1":
    w = bounds(ch)[2] - bounds(ch)[0]
    check(w < (ref[2] - ref[0]) * 0.75, "%r stays narrow" % ch,
          "ink %d vs H %d" % (w, ref[2] - ref[0]))

# The pen turns small closed contours into annuli; the leftover inner offset
# reads as a pinhole in the i/j tittle and in every dot on . : ! ?
def positive_areas(ch):
    rp = RecordingPen(); gs[cmap[ord(ch)]].draw(rp)
    out, cur = [], []
    for op, args in rp.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            ap = AreaPen()
            for o, a in cur: getattr(ap, o)(*a)
            if ap.value > 0: out.append(round(ap.value))
            cur = []
    return out

for ch in "ij.:!?":
    holes = positive_areas(ch)
    check(not holes, "%r dot is solid" % ch, "pinhole areas %s" % holes)
for ch in "oea0%@8":            # ...while real counters must survive
    check(bool(positive_areas(ch)), "%r keeps its counter" % ch)

def raw(cp):
    p = BoundsPen(gs); gs[cmap[cp]].draw(p); return p.bounds

# Box drawing must never lean, even in the italic: a slanted rule cannot meet
# its neighbour above or below, so every border in tmux, vim and htop shears.
# Measured RAW (not de-skewed), and against the font's OWN horizontal rule
# rather than a hardcoded weight, so the test holds at any --weight. A skewed
# vertical would be STROKE + tan(angle) x cell wide -- hundreds of units --
# while the horizontal's thickness would be untouched.
v, h = raw(0x2502), raw(0x2500)
vw, ht = v[2] - v[0], h[3] - h[1]
check(abs(vw - ht) <= 2, "box drawing stays upright",
      "vertical rule %d wide vs horizontal %d thick" % (vw, ht))

# ...and box rules must carry the SAME weight as the letters, or borders look
# like a different hand drew them.
#
# Measure the pen off the UNDERSCORE's ink HEIGHT, not off any width. Two things
# distort widths here and neither touches y: the envelope compensation scales
# skeletons on x only, and the italic shear preserves horizontal distances at
# constant y (so a leaning stem measures stroke/cos(angle) across). The
# underscore is a pen-drawn horizontal over a 16-unit skeleton, so its height is
# stroke + 16 in every face -- verified 84 at weight 68, 112 at 96.
u = raw(ord("_"))
pen = (u[3] - u[1]) - 16
check(abs(vw - pen) <= 2, "box rules match the text stroke",
      "box %d vs pen %d" % (vw, pen))

# a full block must actually cover the whole cell, or art shows gridlines
bp = BoundsPen(gs); gs[cmap[0x2588]].draw(bp)
w = hmtx[cmap[0x2588]][0]
check(bp.bounds is not None
      and bp.bounds[0] <= 0 and bp.bounds[2] >= w
      and bp.bounds[1] <= hhea.descent and bp.bounds[3] >= hhea.ascent,
      "full block covers the cell", "bounds %s vs cell (0,%d)-(%d,%d)"
      % (tuple(round(v) for v in bp.bounds), hhea.descent, w, hhea.ascent))

print("\n%s (%d checks failed)" % ("OK" if not fails else "FAILURES: " + ", ".join(fails),
                                   len(fails)))
sys.exit(1 if fails else 0)
