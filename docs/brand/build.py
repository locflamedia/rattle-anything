"""Draws every file of the brand kit. Change the numbers here, never the drawings.

    uv run --with fonttools docs/brand/build.py

Needs rsvg-convert and ImageMagick. The two fonts (OFL) are fetched into docs/brand/fonts on the first run.
"""
import json
import math
import pathlib
import subprocess
import urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = pathlib.Path(__file__).parent
TOKENS = json.loads((HERE / "tokens.json").read_text())
MOJAVE, INK, BONE, KERATIN, ALARM, MOSS = (TOKENS["color"][n]["value"] for n in ("mojave", "ink", "bone", "keratin", "alarm", "moss"))
FONTS = {"Gabarito": "gabarito/Gabarito%5Bwght%5D.ttf", "MartianMono": "martianmono/MartianMono%5Bwdth,wght%5D.ttf"}


def fetch(name):
    path = HERE / "fonts" / f"{name}.ttf"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{FONTS[name]}", path)
    return path


_cache = {}


def font(name, **axes):
    key = (name, tuple(sorted(axes.items())))
    if key not in _cache:
        f = TTFont(fetch(name))
        at = {a.axisTag: a.defaultValue for a in f["fvar"].axes} | axes
        _cache[key] = instantiateVariableFont(f, at)
    return _cache[key]


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def width(s, size, f, track=0):
    glyphs, cmap = f.getGlyphSet(), f.getBestCmap()
    return sum(glyphs[cmap.get(ord(c), ".notdef")].width for c in s) * size / f["head"].unitsPerEm + track * size * (len(s) - 1)


def text(s, x, y, size, fill, f, track=0, anchor="start"):
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    x -= width(s, size, f, track) * {"start": 0, "middle": .5, "end": 1}[anchor]
    pen = SVGPathPen(glyphs, ntos=n)
    for c in s:
        glyph = glyphs[cmap.get(ord(c), ".notdef")]
        glyph.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyph.width * k + track * size
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def lobe(w, h):
    a, b = w / 2, h / 2
    at = lambda *points: " ".join(f"{n(x * a)} {n(y * b)}" for x, y in points)
    return (f"M{at((-.8, -1))}C{at((-.3, -1.22), (.3, -1.22), (.8, -1))}C{at((1.1, -.8), (1.1, .05), (.86, .55))}"
            f"C{at((.7, 1.02), (.34, 1.06), (0, 1.06))}C{at((-.34, 1.06), (-.7, 1.02), (-.86, .55))}C{at((-1.1, .05), (-1.1, -.8), (-.8, -1))}Z")


def segment(x, y, angle, w, h, paint):
    return f'<path transform="translate({n(x)} {n(y)}) rotate({n(angle)})" d="{lobe(w, h)}" {paint}/>'


SEGMENTS = [(56, 19), (52, 18), (47, 18), (41, 17), (31, 19)]
SMALL_SEGMENTS = [(66, 30), (56, 28), (42, 30)]


def mark(body, rattle, ground, small=False):
    """A rattlesnake in one stroke on a grid of 256. `ground` paints the eye."""
    if small:
        path, stroke, (x, y), lean, turn, gap, segments = "M204 139V178a36 36 0 0 1-36 36H72a28 28 0 0 1 0-56H104a26 26 0 0 0 26-26V78", 46, (205, 118), 2, 4, 7, SMALL_SEGMENTS
        head = f'<path d="M153 80V67a33 33 0 0 0-33-33H63a33 33 0 0 0 0 66H130Z" fill="{body}"/><circle cx="74" cy="60" r="11" fill="{ground}"/>'
    else:
        path, stroke, (x, y), lean, turn, gap, segments = "M203 138V182a32 32 0 0 1-32 32H70a27 27 0 0 1 0-54H112a26 26 0 0 0 26-26V80", 38, (204, 126), 2, 4, 3, SEGMENTS
        head = (f'<path d="M157 80C157 52 134 40 104 40H88C62 40 46 52 46 68S62 96 88 96H130Z" fill="{body}"/>'
                f'<circle cx="86" cy="62" r="8" fill="{ground}"/>'
                f'<path d="M48 72H24M26 72L12 62M26 72L12 82" fill="none" stroke="{rattle}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    out = [f'<path d="{path}" fill="none" stroke="{body}" stroke-width="{stroke}"/>', head]
    for i, (w, h) in enumerate(segments):
        out.append(segment(x, y, 180 + lean, w, h, f'fill="{rattle}"'))
        if i + 1 < len(segments):
            step = h / 2 + gap + segments[i + 1][1] / 2
            lean += turn
            x, y = x + math.sin(math.radians(lean)) * step, y - math.cos(math.radians(lean)) * step
    return "".join(out)


def place(x, y, scale, body):
    return f'<g transform="translate({n(x)} {n(y)}) scale({n(scale) if scale >= .1 else scale})">{body}</g>'


def svg(w, h, body, label="Rattle Anything"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(w)} {n(h)}" width="{n(w)}" height="{n(h)}" role="img" '
            f'aria-label="{label}">{body}</svg>\n')


def rect(x, y, w, h, fill, radius=0):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"' + (f' rx="{radius}"' if radius else "") + "/>"


def png(name, wide, source=None):
    subprocess.run(["rsvg-convert", "-w", str(wide), HERE / f"{source or name}.svg", "-o", HERE / f"{name}.png"], check=True)


BOLD = font("Gabarito", wght=800)
BODY = font("Gabarito", wght=500)
MONO = font("MartianMono", wght=400, wdth=87.5)


def lockup(ink, rattle, ground):
    """The mark is 1.6 capitals tall and stands on their middle line. The margin is a quarter of a capital."""
    size, capital = 200, 200 * BOLD["OS/2"].sCapHeight / BOLD["head"].unitsPerEm
    margin, tall = capital / 4, capital * 1.6
    k = tall / 203
    x = margin + 224 * k + capital * .3
    middle = margin + tall / 2
    return svg(x + width("Rattle Anything", size, BOLD, -.02) + margin, tall + 2 * margin,
               place(margin - 12 * k, middle - 131 * k, k, mark(ink, rattle, ground)) + text("Rattle Anything", x, middle + capital / 2, size, ink, BOLD, -.02))


def tile(small=False):
    k = .8 if small else .76
    return svg(256, 256, rect(0, 0, 256, 256, MOJAVE, 56) + place(128 - 134 * k, 128 - 134 * k, k, mark(INK, INK, MOJAVE, small)))


def write(name, content):
    (HERE / f"{name}.svg").write_text(content)


def files():
    write("mark", svg(256, 256, mark(INK, MOSS, BONE)))
    write("mark-on-dark", svg(256, 256, mark(BONE, MOJAVE, INK)))
    write("mark-one-colour", svg(256, 256, mark(INK, INK, "#FFFFFF")))
    write("mark-small", svg(256, 256, mark(INK, INK, "#FFFFFF", small=True)))
    write("icon", tile())
    write("icon-small", tile(small=True))
    write("lockup-light", lockup(INK, MOSS, BONE))
    write("lockup-dark", lockup(BONE, MOJAVE, INK))
    png("icon-512", 512, "icon")
    png("lockup-light", 1200)
    png("lockup-dark", 1200)
    for size in (16, 32, 48):
        png(f"icon-{size}", size, "icon-small")
    subprocess.run(["magick", *(HERE / f"icon-{s}.png" for s in (16, 32, 48)), HERE / "favicon.ico"], check=True)
    for size in (16, 32, 48):
        (HERE / f"icon-{size}.png").unlink()


def rattle(x, y, states, scale=1):
    paint = {"proved": f'fill="{MOJAVE}"', "matches": f'fill="{KERATIN}"', "differs": f'fill="{ALARM}"',
             "todo": f'fill="none" stroke="{BONE}" stroke-opacity=".8" stroke-width="2" stroke-dasharray="4 3"'}
    out = []
    for i, state in enumerate(states):
        w = (92 - 46 * i / max(len(states) - 1, 1)) * scale
        lift = (-12 if i % 2 else 12) * scale if state == "differs" else 0
        out.append(segment(x + i * 46 * scale, y + lift, -90, w, 38 * scale, paint[state]))
    return "".join(out)


def social():
    b = rect(0, 0, 1280, 640, INK)
    b += place(84 - 12 * .76, 62, .76, mark(BONE, MOJAVE, INK))
    b += text("Rattle Anything", 286, 206, 124, BONE, BOLD, -.02)
    b += text("Check a Rattle port against", 84, 340, 62, BONE, BODY, -.01)
    b += text("the program it replaces.", 84, 410, 62, BONE, BODY, -.01)
    for word, at in (("proved", 0), ("matches", 5), ("differs", 11), ("todo", 14)):
        b += text(word, 110 + at * 46 * 1.03, 484, 22, BONE, MONO)
    b += f'<path d="M0 508C40 508 64 511 96 514C104 515 104 597 96 598C64 601 40 604 0 604Z" fill="{BONE}"/>'
    b += "".join(rect(x, 500, 9, 112, INK) for x in (42, 60, 78))
    b += rattle(128, 556, ["proved"] * 5 + ["matches"] * 6 + ["differs"] * 3 + ["todo"] * 10, 1.03)
    write("social-preview", svg(1280, 640, b))
    png("social-preview", 1280)


def board():
    """Nine panels of 520 by 387 on a sheet of 1600 by 1200."""
    evidence = json.loads((HERE / "../../examples/shop-php/.rattle-anything/evidence.json").read_text())
    proved = {r for f in json.loads((HERE / "../../examples/shop-php/.rattle-anything/proofs.json").read_text())["functions"] for r in f["units"]}
    state = lambda r: "todo" if r["todo"] == r["recorded"] else "differs" if r["matched"] < r["recorded"] else "proved" if r["unit"] in proved else "matches"
    units = [(r["unit"], state(r), r["matched"], r["recorded"]) for r in evidence["units"]]
    units.sort(key=lambda u: ["proved", "matches", "differs", "todo"].index(u[1]))
    wrong = (HERE / "wrong-port.txt").read_text().rstrip("\n").split("\n")
    W, H, G = 520, 387, 13
    out = [rect(0, 0, 1600, 1200, BONE)]

    def panel(i, fill, inside):
        x, y = 7 + (i % 3) * (W + G), 6 + (i // 3) * (H + G)
        out.append(f'<g transform="translate({x} {y})">{rect(0, 0, W, H, fill, 18)}{inside}</g>')

    k = 432 / float(lockup(INK, INK, MOJAVE).split('viewBox="0 0 ')[1].split(" ")[0])
    inner = lambda s: s.split(">", 1)[1].rsplit("</svg>", 1)[0]
    panel(0, MOJAVE, place(44, 150, k, inner(lockup(INK, INK, MOJAVE))) + text("Unofficial. Not affiliated with Anthropic.", 46, 350, 15, INK, BODY))

    grid = "".join(f'<path d="M{x} 0V256M0 {x}H256" stroke="{MOSS}" stroke-opacity=".35" stroke-width=".8"/>' for x in range(0, 257, 32))
    axis = f'<path d="M204 138C205 100 210 66 222 24" fill="none" stroke="{ALARM}" stroke-width="1.6"/>'
    panel(1, "#FFFFFF", place(30, 40, 1.2, grid + mark(INK, MOSS, BONE) + axis)
          + "".join(text(s, 360, 78 + i * 25, 15, INK, BODY) for i, s in enumerate(["Grid of 256", "One stroke of 38", "Five segments, gap 3,", "each narrower and", "leaning 4° further"]))
          + place(360, 232, .42, mark(INK, INK, "#FFFFFF", small=True)) + text("Under 48 px: three segments", 336, 360, 13.5, INK, BODY))

    grow = "".join(rattle(66, 78 + i * 66, ["proved"] * a + ["matches"] * b, .62) for i, (a, b) in enumerate([(1, 0), (2, 2), (4, 4)]))
    panel(2, INK, grow + "".join(text(s, 46, 296 + i * 28, 20, BONE, BODY) for i, s in enumerate(
        ["A rattlesnake gains a segment each time it", "sheds its skin. Here, each part that leaves", "the old program adds one."])))

    panel(3, INK, "".join(text(s, 44, 120 + i * 62, 58, BONE, BOLD, -.02) for i, s in enumerate(["Check a Rattle", "port against", "the program", "it replaces."])))

    names = [("mojave", INK, "proved"), ("keratin", INK, "matches"), ("alarm", INK, "differs"), ("ink", BONE, "text, ground"), ("bone", INK, "ground, text"), ("moss", INK, "Mojave on light")]
    cells = []
    for i, (name, ink, role) in enumerate(names):
        x, y = (i % 3) * W / 3, (i // 3) * H / 2
        value = TOKENS["color"][name]["value"]
        cells.append(rect(x, y, W / 3 + .5, H / 2 + .5, value) + text(name.capitalize(), x + 18, y + 40, 24, ink, BOLD)
                     + text(value, x + 18, y + H / 2 - 40, 14, ink, MONO) + text(role, x + 18, y + H / 2 - 18, 15, ink, BODY))
    x, y = 7 + (4 % 3) * (W + G), 6 + (4 // 3) * (H + G)
    out.append(f'<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath><g transform="translate({x} {y})"><g clip-path="url(#c)">{"".join(cells)}</g></g>')

    panel(5, "#FFFFFF", text("Rg", 40, 158, 150, INK, BOLD, -.03) + text("Gabarito", 250, 96, 30, INK, BOLD)
          + text("800 for names and headings", 250, 126, 17, INK, BODY) + text("500 for sentences", 250, 150, 17, INK, BODY)
          + text("{ }", 40, 304, 92, INK, MONO) + text("Martian Mono", 250, 254, 22, INK, MONO)
          + text("units, counts, commands", 250, 284, 17, INK, BODY) + text("GET /price/:n  16/16", 250, 322, 15, INK, MONO))

    sizes = [(168, 40, False), (96, 232, False), (48, 352, True), (32, 424, True), (16, 480, True)]
    panel(6, KERATIN, "".join(place(x, 214 - s, s / 256, inner(tile(sm))) + text(str(s), x + s / 2, 244, 14, INK, MONO, anchor="middle") for s, x, sm in sizes)
          + text("One colour", 40, 340, 17, INK, BODY) + place(150, 286, .3, mark(INK, INK, KERATIN)) + rect(240, 280, 88, 88, INK, 12) + place(246, 286, .3, mark(BONE, BONE, INK)))

    rows = "".join(text(r, 72, 176 + i * 27, 14, BONE, MONO) + text(f"{m}/{t}", 480, 176 + i * 27, 14, BONE, MONO, anchor="end")
                   + segment(52, 171 + i * 27, -90, 19, 14, f'fill="{dict(proved=MOJAVE, matches=KERATIN, differs=ALARM, todo="none")[s]}"')
                   for i, (r, s, m, t) in enumerate(units))
    panel(7, INK, rattle(66, 78, [s for _, s, _, _ in units], .98) + rows)

    colour = lambda s: "#FF8A70" if s.lstrip().startswith("got") else MOJAVE if s.lstrip().startswith("expected") else BONE
    panel(8, INK, "".join(text(s, 36, 72 + i * 38, 17, colour(s), MONO) for i, s in enumerate(wrong)))
    write("brand-kit", svg(1600, 1200, "".join(out), "Rattle Anything brand kit"))
    png("brand-kit", 1600)


if __name__ == "__main__":
    files()
    social()
    board()
