#!/usr/bin/env fontforge
# -*- coding: utf-8 -*-
"""
build.py — turn Routed Gothic (a proportional stroke font) into a fixed-width
terminal face with full Box Drawing and Block Elements coverage.

    fontforge -script build.py [--source PATH] [--out PATH]

Routed Gothic is a CENTERLINE font: its masters store bare skeletons, and the
upstream build drags a 96-unit circular pen along them at the very end
(generate-fonts.py:407). That ordering is what makes this conversion viable —
every x-axis change happens to a wireframe, so stroke weight is invariant under
condensing. Squeezing 'm' into a mono cell does not thin its stems.

Pipeline:
  1. flatten composites, so per-glyph respacing is safe
  2. disambiguate I / l / 1 / 0, which upstream draws identically
  3. re-space the skeleton to a fixed advance
  4. apply the pen  <-- everything above is pre-stroke, on purpose
  5. emit Box Drawing + Block Elements as exact cell geometry (no pen)
  6. lock the three vertical-metric sets so the cell cannot disagree

Upstream: https://github.com/dse/routed-gothic  (SIL OFL 1.1)
"""
import fontforge, psMat, sys, os, math

# ---------------------------------------------------------------- parameters
W          = 614          # advance width; 0.548 em, close to Menlo's cell aspect
ASC, DESC  = 896, -224    # locked cell -> 1120 tall. ASC clears the acute
                          # accent (887); DESC clears the deepest tail (-215).
# STROKE is set from --weight below. Upstream designed at 96, which measures
# 10.0% of the em -- the same stem as Menlo (9.8%) and Hack (9.8%). It still
# READS heavier than either, because a monoline face never optically thins at
# curves, diagonals or joins, and round terminals add ink at every stroke end.
# So 96 serves as Bold here and the regular is cut lighter.
MINBEAR    = 36           # min gap from stroked edge to cell edge
OVER       = 10           # box-glyph overhang past the cell edge; abutting
                          # edges show antialiasing hairlines, overlapping ones
                          # do not
# (no CAP constant: added geometry reads each glyph's own skeleton bounds)
OFF        = 96           # double-rail offset from the centre axis

DEFAULT_SRC = os.path.expanduser(
    "~/Desktop/routed-gothic-master/src/basefont/routed-gothic-stroke-source.sfd")

HERE     = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(HERE, "fonts")
src, out = DEFAULT_SRC, os.path.join(FONTS_DIR, "ConvairMono-Regular.ttf")
nib, stems, slant, weight, bold = "circular", "serif", 0.0, 68, False
out_given = False
a = sys.argv[1:]
while a:
    if   a[0] == "--source": src = os.path.expanduser(a[1]); a = a[2:]
    elif a[0] == "--out":    out = os.path.expanduser(a[1]); out_given = True; a = a[2:]
    elif a[0] == "--nib":    nib = a[1];                     a = a[2:]
    elif a[0] == "--stems":  stems = a[1];                   a = a[2:]
    elif a[0] == "--slant":  slant = float(a[1]);            a = a[2:]
    elif a[0] == "--weight": weight = int(a[1]);             a = a[2:]
    elif a[0] == "--bold":   bold = True;                    a = a[1:]
    else: sys.exit("unknown argument: %s" % a[0])
STYLE = ("Bold" if bold else "") + ("Italic" if slant else "") or "Regular"
if not out_given:
    out = os.path.join(FONTS_DIR, "ConvairMono-%s.ttf" % STYLE)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
if nib not in ("square", "circular"):
    sys.exit("--nib must be 'square' or 'circular'")
if stems not in ("serif", "bare"):
    sys.exit("--stems must be 'serif' or 'bare'")

if not os.path.exists(src):
    sys.exit("source not found: %s\n"
             "Clone https://github.com/dse/routed-gothic and pass --source "
             "<repo>/src/basefont/routed-gothic-stroke-source.sfd" % src)

STROKE = weight
HEAVY  = int(round(weight * 23.0 / 12.0))   # keeps upstream's 184:96 ratio

X0, X1 = 0, W
Y0, Y1 = DESC, ASC
CX, CY = W / 2.0, (ASC + DESC) / 2.0
H      = STROKE / 2.0

f = fontforge.open(src)
f.selection.all()
f.unlinkReferences()

# ------------------------------------------- 2. disambiguate I / l / 1 / 0
# Upstream draws 'I' and '1' from identical outlines, and 'O' and '0' likewise.
# Fine on a drafting sheet, unreadable in a shell. The zero remedy already
# exists upstream as a drawn glyph; the rest are added to the skeleton, which
# is why they cost two line segments each instead of outline surgery.
f.selection.select("zeroslash"); f.copy()
f.selection.select("zero");      f.paste()

# DRAFTING-AUTHENTIC LETTERFORMS, and what they cost.
#
# Real drafting lettering draws 'I', 'l' and '1' as bare vertical stems -- which
# is exactly why upstream gives 'I' and '1' identical outlines. Serifs on 'I', a
# tail on 'l' and a foot on '1' are engraver / typewriter traits, and adding
# them for terminal legibility is what made this read as Gorton rather than as a
# drawing. They are gone.
#
# The cost is real and deliberate: 'I' and 'l' are now indistinguishable, as
# they are on a drawing, where context disambiguates and a shell prompt does
# not. Two drafting-correct distinctions survive and carry the whole load --
# the slashed zero (standard on drawings and in aviation) and the angled entry
# stroke on '1'.
#
# Added geometry is derived from each glyph's OWN skeleton bounds, never from a
# constant: the skeleton's cap sits at y=696 and its baseline at y=40.
FLAG_1 = (104, 132)    # run and rise of the 1 entry stroke

def addstrokes(name, paths):
    g  = f[name]
    bb = g.boundingBox()
    cx, bot, top = (bb[0] + bb[2]) / 2.0, bb[1], bb[3]
    p  = g.glyphPen(replace=False)
    for pts in paths(cx, bot, top):
        p.moveTo(pts[0])
        for q in pts[1:]:
            p.lineTo(q)
        p.endPath()
    p = None

addstrokes("one", lambda cx, bot, top: [
    [(cx - FLAG_1[0], top - FLAG_1[1]), (cx, top)]])     # entry stroke only

# --stems bare   leaves 'I' and 'l' as upstream drew them, which is what a
#                draughtsman letters -- and in a FIXED CELL it reads as a hole
#                in the line. A bare stem is 112 ink units in a 614 cell: 251
#                units of air per side, against 39 for 'H'. 'IH' then carries
#                290 units of gap where 'HE' carries 75.
# --stems serif  the reason every monospace face ever cut puts crossbars on 'I'
#                and a tail on 'l': they are not decoration, they are how a
#                narrow letter fills its cell. Sized here to land near the
#                narrow-letter cohort ('r' and 't' at 364 ink) rather than to
#                match a full capital.
SERIF_I = 127        # half-width of the I crossbars -> 350 ink
TAIL_L  = 196        # how far the l tail reaches right -> ~304 ink
FOOT_i  = 110        # half-width of the i foot -> ~316 ink
if stems == "serif":
    addstrokes("I", lambda cx, bot, top: [
        [(cx - SERIF_I, top), (cx + SERIF_I, top)],
        [(cx - SERIF_I, bot), (cx + SERIF_I, bot)]])
    addstrokes("l", lambda cx, bot, top: [
        [(cx, bot + 150), (cx, bot + 58), (cx + 16, bot + 21),
         (cx + 56, bot + 2), (cx + 112, bot), (cx + TAIL_L, bot)]])
    # 'i' has the same hole: a bare stem plus a tittle is 112 ink in a 614 cell.
    # A foot serif is what Menlo, Consolas and SF Mono all use here. Its bounds
    # must come from the STEM, not the glyph -- the tittle floats above the stem
    # top, so the glyph bbox would put the foot at the wrong height.
    gi = f["i"]
    stem_bot = min(min(pt.y for pt in c) for c in gi.foreground)
    stem_cx  = (gi.boundingBox()[0] + gi.boundingBox()[2]) / 2.0
    p = gi.glyphPen(replace=False)
    p.moveTo((stem_cx - FOOT_i, stem_bot)); p.lineTo((stem_cx + FOOT_i, stem_bot))
    p.endPath(); p = None

# Narrow letters float in a fixed cell, and the gaps read as holes in a line of
# text. Drafting lettering holds apparent width more evenly than a proportional
# face does, so a few letters are stretched on the skeleton -- free of charge
# here, because the pen has not run yet and cannot smear.
WIDEN = {"r": 1.34, "t": 1.40}
for name, sx in WIDEN.items():
    g  = f[name]
    bb = g.boundingBox()
    cx = (bb[0] + bb[2]) / 2.0
    g.transform(psMat.translate(-cx, 0))
    g.transform(psMat.scale(sx, 1.0))
    g.transform(psMat.translate(cx, 0))

# ------------------------------------------- 2c. hold the envelope across weights
# Ink width is skeleton + pen, so a lighter pen makes EVERY glyph narrower inside
# an unchanged cell. Measured: at weight 68 every letter came out exactly 28
# units (96 - 68) slimmer than at 96 -- H 536->508, n 404->376, o 464->436 -- and
# mean air per side went 70 -> 80. The face spaced loose and looked underset.
#
# A type family keeps its weights on one rhythm. Here that means giving the
# skeleton back whatever the pen gave up, so all four faces share an outer
# envelope as well as an advance.
REF_STROKE = 96          # the weight every width constant below was tuned at
if STROKE != REF_STROKE:
    delta = REF_STROKE - STROKE
    for g in f.glyphs():
        if not g.isWorthOutputting():
            continue
        bb = g.boundingBox()
        cw = bb[2] - bb[0]
        if cw <= 0:
            continue
        # Cap the factor. A bar or a period has a skeleton far smaller than
        # delta, and exact compensation would fatten it to bold width -- the one
        # place a lighter weight genuinely SHOULD read lighter. Real letters sit
        # at 1.06-1.13 and are unaffected by the cap.
        s  = min(1.25, (cw + delta) / float(cw))
        cx = (bb[0] + bb[2]) / 2.0
        g.transform(psMat.translate(-cx, 0))
        g.transform(psMat.scale(s, 1.0))
        g.transform(psMat.translate(cx, 0))

# ------------------------------------------- 3. re-space the skeleton
for g in f.glyphs():
    if not g.isWorthOutputting():
        g.width = W
        continue
    bb  = g.boundingBox()
    cw  = bb[2] - bb[0]
    ink = (cw + STROKE) if cw > 0 else STROKE   # width the pen will produce
    avail = W - 2 * MINBEAR
    if ink > avail and cw > 0:
        g.transform(psMat.scale(float(avail - STROKE) / cw, 1.0))
        bb = g.boundingBox(); cw = bb[2] - bb[0]; ink = cw + STROKE
    g.transform(psMat.translate((W - ink) / 2.0 + STROKE / 2.0 - bb[0], 0))
    g.width = W

# ------------------------------------------- 3a. slant, for the italic
# Order matters twice over.
#
# AFTER respacing, not before. Skewing widens a glyph's bounding box by
# tan(angle) x its height -- 272 units at 22.5 degrees on a cap. Slant first and
# the respacer would read that as overflow and crush every letter to fit. Slant
# after, and the upright proportions are already settled; the lean simply
# overhangs the cell, which is what a monospaced italic is supposed to do. Ink
# may cross the cell edge freely; only the ADVANCE has to stay put.
#
# BEFORE the pen, so a circular nib sweeps a skewed skeleton and every stroke
# keeps its 96 units. Skewing the finished outline instead would stretch it
# along one axis and thin the stems -- the same failure mode that makes
# algorithmic obliques look wrong.
#
# Upstream calls 22.5 degrees the drafting standard and ships a Half Italic at
# 11.25 for when that is too much.
CAP_MID = 368          # (skeleton baseline 40 + cap 696) / 2; upstream's CAP/2
if slant:
    tan = math.tan(math.radians(slant))
    xform = psMat.compose(psMat.skew(math.radians(slant)),
                          psMat.translate(-CAP_MID * tan, 0))
    for g in f.glyphs():
        if not g.isWorthOutputting():
            continue
        keepw = g.width
        g.transform(xform)
        g.width = keepw

# ------------------------------------------- 3b. lift the dots out
# Dots -- the i/j tittle and the marks on . : ; ! ? and the dieresis -- are small
# CLOSED capsules in the skeleton. Stroking a closed contour yields an inner
# offset as well as an outer one, and the inner survives removeOverlap as a hole
# punched clean through the dot.
#
# An earlier version hunted that artifact afterwards by size. That does not
# hold: the sliver measures 32x32 under a circular nib but 80x32 under a square
# one, which crowds the 86-unit '%' counter, and '@' owns a counter smaller than
# either. There is no stable threshold on the OUTPUT.
#
# On the INPUT there is. Sorting every source contour by longest side gives a
# clean break: 22 contours at 64 units (exactly the dots), then 'currency' at
# 80, then the rings -- 'bullet', 'ring' -- at 144, which must stay rings. So
# lift the dots out before the pen runs and lay them back after as solid ink.
DOT_MAX = 72          # above the 64-unit dots, below currency at 80
dots = {}             # glyphname -> [(cx, cy, rx, ry), ...]
for g in f.glyphs():
    layer = g.foreground
    keep = fontforge.layer()
    keep.is_quadratic = layer.is_quadratic
    found = []
    for contour in layer:
        xs = [pt.x for pt in contour]
        ys = [pt.y for pt in contour]
        if not xs:
            continue
        cw_, ch_ = max(xs) - min(xs), max(ys) - min(ys)
        if max(cw_, ch_) < DOT_MAX:
            # an ellipse, not a circle: a condensed glyph squashes its dot too
            found.append(((max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0,
                          (cw_ + STROKE) / 2.0, (ch_ + STROKE) / 2.0))
        else:
            keep += contour
    if found:
        dots[g.glyphname] = found
        g.foreground = keep
        g.width = W

# ------------------------------------------- 4. apply the pen
# NIB SHAPE IS THE WHOLE DRAFTING/ENGRAVER DISTINCTION, and it is a real
# trade-off with no free option.
#
# The linecap argument is INERT here. Every skeleton contour is *closed*: 'I' is
# not a centreline but a 16-unit-wide capsule -- a rounded rectangle whose
# hemispherical ends are baked into the source as beziers. The pen never sees a
# path end, so "butt" and "round" produce identical outlines. Rounded terminals
# are a property of the source geometry, not of the stroke call.
#
#   circular  DEFAULT. Monoline in every direction: measured around 'O', stroke
#             thickness varies 10%, and that is mostly ray-sampling noise. Every
#             terminal is a hemisphere -- the signature of a routed/engraved
#             face, and the honest character of this source.
#   square    a 96x96 nib. Terminals come out flat, which does read as drafting
#             -- but a square nib is a BROAD pen and this source is full of
#             curves. REJECTED after testing: stroke thickness around 'O' swings
#             43% (50px at 0deg, 71.5px at 60deg), so every round letter loses
#             its symmetry and the page reads as uneven. The straight-sided
#             diagonals it was first judged on (X, Z) understated the damage at
#             25-33%; curves are where a broad nib actually shows.
#
# Getting flat terminals AND true monoline means squaring off the capsule ends
# in the source, glyph by glyph. Not attempted. Keep --nib square only for
# comparison; it is not a shippable look for this face.
for g in f.glyphs():
    g.round()
    if nib == "square":
        g.stroke("calligraphic", STROKE, STROKE, 0)
    else:
        g.stroke("circular", STROKE, "round", "round")
    g.removeOverlap()
    g.addExtrema()
    g.width = W

# ------------------------------------------- 4b. lay the dots back as solid ink
for name, marks in dots.items():
    g = f[name]
    p = g.glyphPen(replace=False)
    for dx, dy, rx, ry in marks:
        # clockwise: this font fills on negative area, and a counter-clockwise
        # ring would come back as a hole rather than as ink
        p.moveTo((dx + rx, dy))
        for k in range(1, 33):
            t = -2 * math.pi * k / 32.0
            p.lineTo((dx + rx * math.cos(t), dy + ry * math.sin(t)))
        p.closePath()
    p = None
    g.correctDirection()
    g.removeOverlap()
    g.width = W

# ------------------------------------------- 5. box drawing + block elements
# These bypass the pen entirely. A round cap would bulge at the cell boundary
# and break tiling, and block elements are solid fills, not strokes at all.
def newglyph(cp):
    g = f.createChar(cp, "uni%04X" % cp)
    g.clear(); g.width = W
    return g

def snap(x0, y0, x1, y1):
    if x0 <= X0: x0 = X0 - OVER
    if x1 >= X1: x1 = X1 + OVER
    if y0 <= Y0: y0 = Y0 - OVER
    if y1 >= Y1: y1 = Y1 + OVER
    return x0, y0, x1, y1

def rects(g, rs):
    p = g.glyphPen()
    for r in rs:
        x0, y0, x1, y1 = snap(*r)
        if x1 - x0 <= 0 or y1 - y0 <= 0: continue
        p.moveTo((x0, y0)); p.lineTo((x1, y0))
        p.lineTo((x1, y1)); p.lineTo((x0, y1)); p.closePath()
    p = None
    g.removeOverlap()
    g.correctDirection()      # rects come out counter-clockwise; TrueType fills
                              # on clockwise, and fontlint flags the rest

def T(w): return 0 if w == 0 else (STROKE if w == 1 else HEAVY)

def junction(u, r, d, l, dash=0):
    """arms weighted 0=none 1=light 2=heavy; dash=n cuts the run into n dashes"""
    if dash:
        t = T(r or l or u or d)
        if r or l:
            seg = (X1 - X0) / float(dash); ink = seg * 0.62
            return [(X0 + i*seg + (seg-ink)/2, CY - t/2,
                     X0 + i*seg + (seg-ink)/2 + ink, CY + t/2) for i in range(dash)]
        seg = (Y1 - Y0) / float(dash); ink = seg * 0.62
        return [(CX - t/2, Y0 + i*seg + (seg-ink)/2,
                 CX + t/2, Y0 + i*seg + (seg-ink)/2 + ink) for i in range(dash)]
    tv, th = max(T(u), T(d)), max(T(r), T(l))
    o = []
    if u: o.append((CX - T(u)/2, CY - max(th, T(u))/2, CX + T(u)/2, Y1))
    if d: o.append((CX - T(d)/2, Y0, CX + T(d)/2, CY + max(th, T(d))/2))
    if l: o.append((X0, CY - T(l)/2, CX + max(tv, T(l))/2, CY + T(l)/2))
    if r: o.append((CX - max(tv, T(r))/2, CY - T(r)/2, X1, CY + T(r)/2))
    return o

J = {
 0x2500:(0,1,0,1), 0x2501:(0,2,0,2), 0x2502:(1,0,1,0), 0x2503:(2,0,2,0),
 0x250C:(0,1,1,0), 0x250D:(0,2,1,0), 0x250E:(0,1,2,0), 0x250F:(0,2,2,0),
 0x2510:(0,0,1,1), 0x2511:(0,0,1,2), 0x2512:(0,0,2,1), 0x2513:(0,0,2,2),
 0x2514:(1,1,0,0), 0x2515:(1,2,0,0), 0x2516:(2,1,0,0), 0x2517:(2,2,0,0),
 0x2518:(1,0,0,1), 0x2519:(1,0,0,2), 0x251A:(2,0,0,1), 0x251B:(2,0,0,2),
 0x251C:(1,1,1,0), 0x251D:(1,2,1,0), 0x251E:(2,1,1,0), 0x251F:(1,1,2,0),
 0x2520:(2,1,2,0), 0x2521:(2,2,1,0), 0x2522:(1,2,2,0), 0x2523:(2,2,2,0),
 0x2524:(1,0,1,1), 0x2525:(1,0,1,2), 0x2526:(2,0,1,1), 0x2527:(1,0,2,1),
 0x2528:(2,0,2,1), 0x2529:(2,0,1,2), 0x252A:(1,0,2,2), 0x252B:(2,0,2,2),
 0x252C:(0,1,1,1), 0x252D:(0,1,1,2), 0x252E:(0,2,1,1), 0x252F:(0,2,1,2),
 0x2530:(0,1,2,1), 0x2531:(0,1,2,2), 0x2532:(0,2,2,1), 0x2533:(0,2,2,2),
 0x2534:(1,1,0,1), 0x2535:(1,1,0,2), 0x2536:(1,2,0,1), 0x2537:(1,2,0,2),
 0x2538:(2,1,0,1), 0x2539:(2,1,0,2), 0x253A:(2,2,0,1), 0x253B:(2,2,0,2),
 0x253C:(1,1,1,1), 0x253D:(1,1,1,2), 0x253E:(1,2,1,1), 0x253F:(1,2,1,2),
 0x2540:(2,1,1,1), 0x2541:(1,1,2,1), 0x2542:(2,1,2,1), 0x2543:(2,1,1,2),
 0x2544:(2,2,1,1), 0x2545:(1,1,2,2), 0x2546:(1,2,2,1), 0x2547:(2,2,1,2),
 0x2548:(1,2,2,2), 0x2549:(2,1,2,2), 0x254A:(2,2,2,1), 0x254B:(2,2,2,2),
 0x2574:(0,0,0,1), 0x2575:(1,0,0,0), 0x2576:(0,1,0,0), 0x2577:(0,0,1,0),
 0x2578:(0,0,0,2), 0x2579:(2,0,0,0), 0x257A:(0,2,0,0), 0x257B:(0,0,2,0),
 0x257C:(0,2,0,1), 0x257D:(1,0,2,0), 0x257E:(0,1,0,2), 0x257F:(2,0,1,0),
}
DASH = {0x2504:((0,1,0,1),3), 0x2505:((0,2,0,2),3), 0x2506:((1,0,1,0),3),
        0x2507:((2,0,2,0),3), 0x2508:((0,1,0,1),4), 0x2509:((0,2,0,2),4),
        0x250A:((1,0,1,0),4), 0x250B:((2,0,2,0),4), 0x254C:((0,1,0,1),2),
        0x254D:((0,2,0,2),2), 0x254E:((1,0,1,0),2), 0x254F:((2,0,2,0),2)}

made = 0
for cp, arms in J.items():
    rects(newglyph(cp), junction(*arms)); made += 1
for cp, (arms, n) in DASH.items():
    rects(newglyph(cp), junction(*arms, dash=n)); made += 1

# double rails: two parallel lines, split where a crossing rail interrupts them
UH, LH = CY + OFF, CY - OFF
LV, RV = CX - OFF, CX + OFF
def hr(y, x0, x1): return (x0, y - H, x1, y + H)
def vr(x, y0, y1): return (x - H, y0, x + H, y1)
D = {
 0x2550: [hr(UH,X0,X1), hr(LH,X0,X1)],
 0x2551: [vr(LV,Y0,Y1), vr(RV,Y0,Y1)],
 0x2554: [hr(UH,LV-H,X1), hr(LH,RV-H,X1), vr(LV,Y0,UH+H), vr(RV,Y0,LH+H)],
 0x2557: [hr(UH,X0,RV+H), hr(LH,X0,LV+H), vr(LV,Y0,LH+H), vr(RV,Y0,UH+H)],
 0x255A: [hr(UH,RV-H,X1), hr(LH,LV-H,X1), vr(LV,LH-H,Y1), vr(RV,UH-H,Y1)],
 0x255D: [hr(UH,X0,LV+H), hr(LH,X0,RV+H), vr(LV,UH-H,Y1), vr(RV,LH-H,Y1)],
 0x2560: [vr(LV,Y0,Y1), vr(RV,Y0,LH+H), vr(RV,UH-H,Y1), hr(UH,RV-H,X1), hr(LH,RV-H,X1)],
 0x2563: [vr(RV,Y0,Y1), vr(LV,Y0,LH+H), vr(LV,UH-H,Y1), hr(UH,X0,LV+H), hr(LH,X0,LV+H)],
 0x2566: [hr(UH,X0,X1), hr(LH,X0,LV+H), hr(LH,RV-H,X1), vr(LV,Y0,LH+H), vr(RV,Y0,LH+H)],
 0x2569: [hr(LH,X0,X1), hr(UH,X0,LV+H), hr(UH,RV-H,X1), vr(LV,UH-H,Y1), vr(RV,UH-H,Y1)],
 0x256C: [hr(UH,X0,LV+H), hr(UH,RV-H,X1), hr(LH,X0,LV+H), hr(LH,RV-H,X1),
          vr(LV,Y0,LH+H), vr(LV,UH-H,Y1), vr(RV,Y0,LH+H), vr(RV,UH-H,Y1)],
 0x2552: [hr(UH,CX-H,X1), hr(LH,CX-H,X1), vr(CX,Y0,UH+H)],
 0x2553: [hr(CY,LV-H,X1), vr(LV,Y0,CY+H), vr(RV,Y0,CY+H)],
 0x2555: [hr(UH,X0,CX+H), hr(LH,X0,CX+H), vr(CX,Y0,UH+H)],
 0x2556: [hr(CY,X0,RV+H), vr(LV,Y0,CY+H), vr(RV,Y0,CY+H)],
 0x2558: [hr(UH,CX-H,X1), hr(LH,CX-H,X1), vr(CX,LH-H,Y1)],
 0x2559: [hr(CY,LV-H,X1), vr(LV,CY-H,Y1), vr(RV,CY-H,Y1)],
 0x255B: [hr(UH,X0,CX+H), hr(LH,X0,CX+H), vr(CX,LH-H,Y1)],
 0x255C: [hr(CY,X0,RV+H), vr(LV,CY-H,Y1), vr(RV,CY-H,Y1)],
 0x255E: [vr(CX,Y0,Y1), hr(UH,CX-H,X1), hr(LH,CX-H,X1)],
 0x255F: [hr(CY,LV-H,X1), vr(LV,Y0,Y1), vr(RV,Y0,Y1)],
 0x2561: [vr(CX,Y0,Y1), hr(UH,X0,CX+H), hr(LH,X0,CX+H)],
 0x2562: [hr(CY,X0,RV+H), vr(LV,Y0,Y1), vr(RV,Y0,Y1)],
 0x2564: [hr(UH,X0,X1), hr(LH,X0,X1), vr(CX,Y0,LH+H)],
 0x2565: [hr(CY,X0,X1), vr(LV,Y0,CY+H), vr(RV,Y0,CY+H)],
 0x2567: [hr(UH,X0,X1), hr(LH,X0,X1), vr(CX,UH-H,Y1)],
 0x2568: [hr(CY,X0,X1), vr(LV,CY-H,Y1), vr(RV,CY-H,Y1)],
 0x256A: [vr(CX,Y0,Y1), hr(UH,X0,X1), hr(LH,X0,X1)],
 0x256B: [hr(CY,X0,X1), vr(LV,Y0,Y1), vr(RV,Y0,Y1)],
}
for cp, rs in D.items():
    rects(newglyph(cp), rs); made += 1

# Arcs and diagonals are the one place the pen is welcome again -- and here it
# stays CIRCULAR whatever the letters use, with butt caps. These are open paths,
# so the cap argument does apply; and a box rule must measure exactly STROKE
# across in every direction to meet the straight rails, which a broad nib would
# break on the diagonals.
R = 210
for cp, (sx, sy) in {0x256D:(1,-1), 0x256E:(-1,-1), 0x256F:(-1,1), 0x2570:(1,1)}.items():
    g = newglyph(cp); p = g.glyphPen()
    ex = (X1 + OVER) if sx > 0 else (X0 - OVER)
    ey = (Y1 + OVER) if sy > 0 else (Y0 - OVER)
    p.moveTo((ex, CY)); p.lineTo((CX + sx*R, CY))
    for k in range(1, 17):                       # quarter arc as a polyline
        t = (math.pi / 2.0) * k / 16.0
        p.lineTo((CX + sx*R*math.cos(t), CY + sy*R*math.sin(t)))
    p.lineTo((CX, ey)); p.endPath(); p = None
    g.stroke("circular", STROKE, "butt", "round")
    g.removeOverlap(); g.correctDirection(); made += 1

DL, DR, DB, DT = X0 - OVER, X1 + OVER, Y0 - OVER, Y1 + OVER
for cp, segs in {0x2571:[((DL,DB),(DR,DT))], 0x2572:[((DL,DT),(DR,DB))],
                 0x2573:[((DL,DB),(DR,DT)), ((DL,DT),(DR,DB))]}.items():
    g = newglyph(cp); p = g.glyphPen()
    for s, e in segs: p.moveTo(s); p.lineTo(e); p.endPath()
    p = None
    g.stroke("circular", STROKE, "butt", "round")
    g.removeOverlap(); g.correctDirection(); made += 1

CH = Y1 - Y0
B = {0x2588:[(X0,Y0,X1,Y1)], 0x2580:[(X0,CY,X1,Y1)], 0x2584:[(X0,Y0,X1,CY)],
     0x258C:[(X0,Y0,CX,Y1)], 0x2590:[(CX,Y0,X1,Y1)],
     0x2594:[(X0,Y1-CH/8,X1,Y1)], 0x2595:[(X1-W/8.0,Y0,X1,Y1)],
     0x2596:[(X0,Y0,CX,CY)], 0x2597:[(CX,Y0,X1,CY)],
     0x2598:[(X0,CY,CX,Y1)], 0x259D:[(CX,CY,X1,Y1)],
     0x2599:[(X0,CY,CX,Y1),(X0,Y0,X1,CY)], 0x259A:[(X0,CY,CX,Y1),(CX,Y0,X1,CY)],
     0x259B:[(X0,CY,X1,Y1),(X0,Y0,CX,CY)], 0x259C:[(X0,CY,X1,Y1),(CX,Y0,X1,CY)],
     0x259E:[(CX,CY,X1,Y1),(X0,Y0,CX,CY)], 0x259F:[(CX,CY,X1,Y1),(X0,Y0,X1,CY)]}
for i in range(1, 8):
    B[0x2580 + i] = [(X0, Y0, X1, Y0 + CH*i/8.0)]          # lower eighths
    B[0x2588 + i] = [(X0, Y0, X0 + W*(8-i)/8.0, Y1)]       # left eighths
for cp, rs in B.items():
    rects(newglyph(cp), rs); made += 1

for cp, keep in ((0x2591, lambda i, j: (i + j) % 4 == 0),
                 (0x2592, lambda i, j: (i + j) % 2 == 0),
                 (0x2593, lambda i, j: (i + j) % 4 != 0)):
    NX, NY = 8, 14
    dx, dy = W / float(NX), CH / float(NY)
    # Inset each cell by a hair. A checkerboard's squares meet corner to corner,
    # which is a degenerate self-intersection -- these three were the worst
    # offenders in fontlint by a wide margin (91 duplicate points in U+2592).
    # 2 units on a ~77x80 cell is invisible and separates them cleanly.
    EPS = 2
    rects(newglyph(cp), [(X0+i*dx+EPS, Y0+j*dy+EPS,
                          X0+(i+1)*dx-EPS, Y0+(j+1)*dy-EPS)
                         for i in range(NX) for j in range(NY) if keep(i, j)])
    made += 1

# glyphPen(replace=True) resets the advance, so re-assert it after all drawing
for g in f.glyphs():
    g.width = W

# ------------------------------------------- 6. lock the vertical metrics
# Upstream advertised three different cell heights (hhea 1722, typo 1116,
# win 1630). Terminals disagree about which to honour, and box geometry drawn
# to one of them tears against the others. Pin all three to the same number.
f.ascent, f.descent = ASC, -DESC
f.hhea_ascent,      f.hhea_descent,      f.hhea_linegap      = ASC, DESC, 0
f.os2_typoascent,   f.os2_typodescent,   f.os2_typolinegap   = ASC, DESC, 0
f.os2_winascent,    f.os2_windescent                         = ASC, -DESC
for attr in ("hhea_ascent_add", "hhea_descent_add", "os2_typoascent_add",
             "os2_typodescent_add", "os2_winascent_add", "os2_windescent_add"):
    setattr(f, attr, 0)
f.os2_use_typo_metrics = True

panose = list(f.os2_panose); panose[3] = 9      # bProportion = Monospaced
f.os2_panose = tuple(panose)

# Upstream's kerning survives the conversion and must not: a monospace font
# kerns by definition zero, and these 23 pairs (-32 to -128, 'T'->',', 'A'->'V'
# and friends) were fitted to the ORIGINAL proportional widths. A terminal
# ignores GPOS, but a browser does not -- which is enough to pull specimen.html
# off the fixed grid it exists to demonstrate.
for lookup in f.gpos_lookups:
    f.removeLookup(lookup)

# One family, four faces. The style bits matter as much as the names: a face
# that leans but does not DECLARE itself italic gets synthetically slanted again
# on top, and one that is heavy but not declared bold gets synthetically
# emboldened. Both produce the smeared stems this whole build exists to avoid.
subfamily = {"Regular": "Regular", "Bold": "Bold",
             "Italic": "Italic", "BoldItalic": "Bold Italic"}[STYLE]
f.familyname = "Convair Mono"
f.version    = "0.1.0"
f.fontname   = "ConvairMono-%s" % STYLE
f.fullname   = "Convair Mono" + ("" if STYLE == "Regular" else " " + subfamily)
f.weight     = "Bold" if bold else "Book"
f.italicangle = -slant if slant else 0
f.os2_weight = 700 if bold else 400
sm = (0x20 if bold else 0) | (0x01 if slant else 0)
f.os2_stylemap = sm if sm else 0x40          # 0x40 = REGULAR
f.appendSFNTName("English (US)", "SubFamily", subfamily)

# Name IDs 13 and 14 are how a font declares its licence to software that never
# sees the repo -- font managers, foundries, Google Fonts' checks, fontbakery.
# An OFL font without them reads as unlicensed. 9 and 11 are conventional.
f.appendSFNTName("English (US)", "Designer",
                 "Darren Embry (Routed Gothic); monospaced derivative by Skip Levens")
f.appendSFNTName("English (US)", "Vendor URL",
                 "https://github.com/GiantRavens/convair-mono")
f.appendSFNTName("English (US)", "Designer URL", "https://webonastick.com/fonts/routed-gothic/")
f.appendSFNTName("English (US)", "License",
                 "This Font Software is licensed under the SIL Open Font License, "
                 "Version 1.1. This license is available with a FAQ at "
                 "https://openfontlicense.org")
f.appendSFNTName("English (US)", "License URL", "https://openfontlicense.org")
f.appendSFNTName("English (US)", "Descriptor",
                 "A fixed-width terminal face derived from Routed Gothic, the "
                 "single-stroke gothic lettering of mid-century technical drawings. "
                 "Full Box Drawing and Block Elements coverage drawn at the text "
                 "stroke weight.")
f.copyright  = (
    "Convair Mono is a monospaced derivative of Routed Gothic by Darren Embry "
    "(https://webonastick.com/fonts/routed-gothic/), used under the SIL Open "
    "Font License 1.1. 'Routed Gothic' is a Reserved Font Name and is not used "
    "by this derivative. This font is likewise licensed under the SIL OFL 1.1.")

f.generate(out)
print("wrote %s" % out)
print("  %d box/block glyphs, cell %d x %d units, advance %.3f em" %
      (made, W, CH, W / float(CH)))
