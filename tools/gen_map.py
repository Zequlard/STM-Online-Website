"""Generates assets/map.svg: a tactical drop-zone map used as the site's key art.

Real contour lines (marching squares over a smooth height field), a safe-zone
ring, three class tokens and a few parachutes. Self-contained: no external
fonts or resources, so it can be used as an <img>.

Colours follow the game's Palette.swift: sword (S) orange, shield/tank (T) blue,
mage (M) purple, on the ink background. The arrows on the triangle show the
game's counter rule: shield beats sword, sword beats mage, mage beats shield.

usage: python3 tools/gen_map.py assets/map.svg
"""
import math
import sys
from collections import defaultdict

OUT = sys.argv[1]
SIZE = 1200
C = SIZE / 2

# ---------------------------------------------------------------- height field
BUMPS = [  # x, y, radius, height
    (330, 760, 300, 1.00),
    (860, 330, 250, 0.85),
    (930, 900, 210, 0.60),
    (250, 250, 190, 0.55),
    (620, 560, 170, -0.35),
    (1080, 620, 160, 0.40),
    (560, 1060, 180, 0.45),
]


def height(x, y):
    h = 0.0
    for bx, by, r, a in BUMPS:
        d2 = ((x - bx) ** 2 + (y - by) ** 2) / (r * r)
        h += a * math.exp(-d2)
    h += 0.07 * math.sin(x / 97.0 + 1.3) * math.cos(y / 83.0 - 0.4)
    h += 0.05 * math.sin((x + y) / 61.0)
    return h


N = 97  # grid nodes per side
STEP = SIZE / (N - 1)
FIELD = [[height(i * STEP, j * STEP) for i in range(N)] for j in range(N)]

TABLE = {
    1: [("L", "B")], 2: [("B", "R")], 3: [("L", "R")], 4: [("T", "R")],
    5: [("T", "L"), ("B", "R")], 6: [("T", "B")], 7: [("T", "L")],
    8: [("T", "L")], 9: [("T", "B")], 10: [("T", "R"), ("L", "B")],
    11: [("T", "R")], 12: [("L", "R")], 13: [("B", "R")], 14: [("L", "B")],
}


def contour(level):
    """Marching squares, stitched into polylines. Returns [(points, closed)]."""
    segs = []
    for j in range(N - 1):
        for i in range(N - 1):
            code = ((FIELD[j][i] > level) * 8 + (FIELD[j][i + 1] > level) * 4
                    + (FIELD[j + 1][i + 1] > level) * 2 + (FIELD[j + 1][i] > level))
            edges = {"T": ("h", i, j), "B": ("h", i, j + 1),
                     "L": ("v", i, j), "R": ("v", i + 1, j)}
            for a, b in TABLE.get(code, []):
                segs.append((edges[a], edges[b]))

    def point(edge):
        kind, i, j = edge
        if kind == "h":
            a, b = FIELD[j][i], FIELD[j][i + 1]
            return ((i + (level - a) / (b - a)) * STEP, j * STEP)
        a, b = FIELD[j][i], FIELD[j + 1][i]
        return (i * STEP, (j + (level - a) / (b - a)) * STEP)

    touching = defaultdict(list)
    for idx, (a, b) in enumerate(segs):
        touching[a].append(idx)
        touching[b].append(idx)
    used = [False] * len(segs)
    lines = []
    for start in range(len(segs)):
        if used[start]:
            continue
        used[start] = True
        chain = list(segs[start])
        for forward in (True, False):
            while True:
                end = chain[-1] if forward else chain[0]
                nxt = next((k for k in touching[end] if not used[k]), None)
                if nxt is None:
                    break
                used[nxt] = True
                p, q = segs[nxt]
                other = q if p == end else p
                if forward:
                    chain.append(other)
                else:
                    chain.insert(0, other)
        closed = len(chain) > 3 and chain[0] == chain[-1]
        pts = [point(e) for e in chain]
        if closed:
            pts.pop()
        lines.append((pts, closed))
    return lines


def smooth(pts, closed):
    """Catmull-Rom spline through pts, written as cubic Beziers."""
    pts = pts[::2] if len(pts) > 8 else pts
    n = len(pts)
    if n < 3:
        return ""

    def at(k):
        return pts[k % n] if closed else pts[max(0, min(n - 1, k))]

    d = "M%.0f %.0f" % pts[0]
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        d += "C%.0f %.0f %.0f %.0f %.0f %.0f" % (
            p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
            p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6,
            p2[0], p2[1])
    return d + ("Z" if closed else "")


flat = [v for row in FIELD for v in row]
lo, hi = min(flat), max(flat)
LEVELS = 15
thin, bold = [], []
for k in range(1, LEVELS):
    level = lo + (hi - lo) * k / LEVELS
    for pts, closed in contour(level):
        if len(pts) < 6:
            continue
        (bold if k % 4 == 0 else thin).append(smooth(pts, closed))

# ------------------------------------------------------------------ ring ticks
ticks_minor, ticks_major = [], []
for deg in range(0, 360, 5):
    a = math.radians(deg)
    major = deg % 30 == 0
    r1, r2 = (452, 474) if major else (460, 470)
    seg = "M%.1f %.1f L%.1f %.1f" % (C + r1 * math.cos(a), C + r1 * math.sin(a),
                                     C + r2 * math.cos(a), C + r2 * math.sin(a))
    (ticks_major if major else ticks_minor).append(seg)

# ---------------------------------------------------------------- class tokens
TOKEN_R = 232
TOKENS = []
for letter, colour, deg in (("S", "#ff8a3d", -90), ("T", "#4c8dff", 30), ("M", "#b46bff", 150)):
    a = math.radians(deg)
    TOKENS.append((letter, colour, C + TOKEN_R * math.cos(a), C + TOKEN_R * math.sin(a)))
triangle = "M" + "L".join("%.1f %.1f" % (x, y) for _, _, x, y in TOKENS) + "Z"
POS = {letter: (x, y, colour) for letter, colour, x, y in TOKENS}


def beats(winner, loser):
    """A chevron at the middle of the edge, pointing from the winner to the loser."""
    x1, y1, colour = POS[winner]
    x2, y2, _ = POS[loser]
    deg = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return (f'<path d="M-9-8L4 0L-9 8" transform="translate({(x1 + x2) / 2:.1f} {(y1 + y2) / 2:.1f}) rotate({deg:.1f})" '
            f'stroke="{colour}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>')


counters = beats("T", "S") + beats("S", "M") + beats("M", "T")


def token(letter, colour, x, y, delay):
    return f'''
  <g transform="translate({x:.1f} {y:.1f})">
    <circle r="78" fill="{colour}" opacity=".22" filter="url(#soft)"/>
    <circle class="pulse" r="58" stroke="{colour}" stroke-width="2" style="animation-delay:{delay}s"/>
    <circle r="56" fill="{colour}"/>
    <circle r="56" fill="url(#shine)"/>
    <circle r="45" stroke="#0e1622" stroke-opacity=".2" stroke-width="2.5"/>
    <text class="glyph" y="1" dy=".36em" text-anchor="middle">{letter}</text>
  </g>'''


def parachute(x, y, colour, scale, delay, drop):
    return f'''
  <g transform="translate({x} {y}) scale({scale})">
    <path d="M0 62V{drop}" stroke="#fff" stroke-opacity=".28" stroke-width="2" stroke-dasharray="2 9" stroke-linecap="round"/>
    <path d="M-9 {drop - 9}l18 18m0-18l-18 18" stroke="#fff" stroke-opacity=".45" stroke-width="2.5" stroke-linecap="round" transform="translate(0 9)"/>
    <g class="float" style="animation-delay:{delay}s">
      <path d="M-44 0L0 50M-15 2L0 50M15 2L0 50M44 0L0 50" stroke="#fff" stroke-opacity=".55" stroke-width="1.6"/>
      <path d="M-46 2C-46-52 46-52 46 2Q31-9 15 2Q0-9-15 2Q-31-9-46 2Z" fill="{colour}"/>
      <path d="M-15 2C-17-22-10-38 0-39C10-38 17-22 15 2Q0-9-15 2Z" fill="#fff" fill-opacity=".3"/>
      <path d="M-46 2C-46-52 46-52 46 2" stroke="#fff" stroke-opacity=".35" stroke-width="2"/>
      <rect x="-8" y="47" width="16" height="16" rx="5" fill="#eef0f8"/>
    </g>
  </g>'''


def spark(x, y, size, delay):
    s = size
    return (f'<path class="twinkle" style="animation-delay:{delay}s" fill="#ffc531" '
            f'd="M{x} {y - s}Q{x + s * .18} {y - s * .18} {x + s} {y}Q{x + s * .18} {y + s * .18} {x} {y + s}'
            f'Q{x - s * .18} {y + s * .18} {x - s} {y}Q{x - s * .18} {y - s * .18} {x} {y - s}Z"/>')


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" fill="none">
<title>盾法劍 STM Online 空降地圖</title>
<defs>
  <radialGradient id="fade" cx="{C}" cy="{C}" r="{C}" gradientUnits="userSpaceOnUse">
    <stop offset=".5" stop-color="#fff"/>
    <stop offset=".98" stop-color="#fff" stop-opacity="0"/>
  </radialGradient>
  <mask id="edge" maskUnits="userSpaceOnUse" x="0" y="0" width="{SIZE}" height="{SIZE}">
    <rect width="{SIZE}" height="{SIZE}" fill="url(#fade)"/>
  </mask>
  <radialGradient id="zone" cx="{C}" cy="{C}" r="372" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#2ee6a6" stop-opacity=".16"/>
    <stop offset=".7" stop-color="#2ee6a6" stop-opacity=".06"/>
    <stop offset="1" stop-color="#2ee6a6" stop-opacity=".12"/>
  </radialGradient>
  <radialGradient id="shine" cx=".32" cy=".26" r=".8">
    <stop offset="0" stop-color="#fff" stop-opacity=".45"/>
    <stop offset=".45" stop-color="#fff" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity=".16"/>
  </radialGradient>
  <filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="16"/></filter>
  <filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="9"/></filter>
  <pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse">
    <path d="M50 43v14M43 50h14" stroke="#fff" stroke-opacity=".16" stroke-width="1.5" stroke-linecap="round"/>
  </pattern>
  <path id="orbit" d="M{C - 418} {C}a418 418 0 1 1 836 0a418 418 0 1 1-836 0"/>
</defs>
<style>
  .glyph{{font:800 58px ui-rounded,"SF Pro Rounded",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;fill:#0e1622}}
  .micro{{font:600 15px ui-monospace,"SF Mono",Menlo,Consolas,"PingFang TC","Noto Sans TC","Microsoft JhengHei",monospace;letter-spacing:.42em;fill:#eef0f8}}
  .spin{{transform-origin:{C}px {C}px;animation:spin 240s linear infinite}}
  .spin.back{{animation-duration:320s;animation-direction:reverse}}
  .pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 3.6s ease-out infinite}}
  .float{{transform-box:fill-box;transform-origin:50% 0;animation:float 6s ease-in-out infinite alternate}}
  .twinkle{{transform-box:fill-box;transform-origin:center;animation:twinkle 3.2s ease-in-out infinite}}
  .breathe{{transform-origin:{C}px {C}px;animation:breathe 7s ease-in-out infinite alternate}}
  @keyframes spin{{to{{transform:rotate(360deg)}}}}
  @keyframes pulse{{0%{{transform:scale(1);opacity:.7}}70%,100%{{transform:scale(1.55);opacity:0}}}}
  @keyframes float{{from{{transform:translateY(-9px) rotate(-4deg)}}to{{transform:translateY(9px) rotate(4deg)}}}}
  @keyframes twinkle{{0%,100%{{transform:scale(.55);opacity:.35}}50%{{transform:scale(1);opacity:1}}}}
  @keyframes breathe{{from{{transform:scale(1)}}to{{transform:scale(.975)}}}}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>

<g mask="url(#edge)">
  <rect width="{SIZE}" height="{SIZE}" fill="url(#grid)"/>
  <path d="{''.join(thin)}" stroke="#93a4ff" stroke-opacity=".17" stroke-width="1.4"/>
  <path d="{''.join(bold)}" stroke="#93a4ff" stroke-opacity=".34" stroke-width="2"/>
</g>

<g class="spin">
  <path d="{''.join(ticks_minor)}" stroke="#eef0f8" stroke-opacity=".28" stroke-width="1.5" stroke-linecap="round"/>
  <path d="{''.join(ticks_major)}" stroke="#eef0f8" stroke-opacity=".6" stroke-width="2.5" stroke-linecap="round"/>
</g>
<g class="spin back" opacity=".5">
  <text class="micro"><textPath href="#orbit" startOffset="2%">SAFE ZONE</textPath></text>
  <text class="micro"><textPath href="#orbit" startOffset="35.3%">STM ONLINE</textPath></text>
  <text class="micro"><textPath href="#orbit" startOffset="68.6%">DROP IN</textPath></text>
</g>

<g class="breathe">
  <circle cx="{C}" cy="{C}" r="372" fill="url(#zone)"/>
  <circle cx="{C}" cy="{C}" r="372" stroke="#2ee6a6" stroke-width="10" opacity=".55" filter="url(#glow)"/>
  <circle cx="{C}" cy="{C}" r="372" stroke="#2ee6a6" stroke-width="3"/>
</g>
<circle cx="655" cy="580" r="122" stroke="#eef0f8" stroke-opacity=".7" stroke-width="2" stroke-dasharray="11 9"/>

<path d="{triangle}" stroke="#eef0f8" stroke-opacity=".4" stroke-width="2" stroke-dasharray="2 10" stroke-linecap="round"/>
{counters}
{''.join(token(l, c, x, y, i * 1.2) for i, (l, c, x, y) in enumerate(TOKENS))}
{parachute(196, 316, "#ff8a3d", 1.0, 0, 190)}
{parachute(1010, 250, "#b46bff", .82, -2.2, 170)}
{parachute(985, 868, "#4c8dff", .9, -4.1, 150)}
{spark(318, 1010, 15, 0)}{spark(872, 130, 11, -1.1)}{spark(120, 610, 10, -2)}{spark(1096, 566, 13, -.6)}{spark(560, 96, 9, -2.6)}
</svg>
'''

with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print("wrote", OUT, len(svg), "bytes;", len(thin), "thin +", len(bold), "bold contours")
