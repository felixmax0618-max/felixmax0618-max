"""Renders the profile README's SVG slices into assets/.

Every slice is part of one continuous console frame. Run fetch.py first to refresh
data/*.json; this script only reads those files and draws.

Every slice is W wide, a multiple of 40px tall (so the grid lines up across slices),
and draws the same side rails; only the first slice has the top edge and title bar,
only the last one closes the frame.
"""
import base64, datetime, hashlib, html, io, json, math, pathlib, re, textwrap

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = HERE / "data"
OUT = ROOT / "assets"
FONT_DIR = HERE / "fonts"
CYAN, MAGENTA, GREEN = "#00d9ff", "#ff2bd6", "#3fb950"
W, M = 880, 16            # slice width, transparent side margin (room for the glow)
FL, FR = M, W - M         # frame left / right
X = 52                    # text left edge
e = html.escape

# Discord 버튼 미세 오프셋(필요 시 X/Y 값만 조절)
DISCORD_OFFSET_X = 0
DISCORD_OFFSET_Y = 0


def visible(markup):
    """The characters a piece of SVG markup actually displays (so the font subset never misses one)."""
    return html.unescape(re.sub(r"<[^>]+>", "", markup))


def faces(text, weights=(400, 700)):
    text += "0123456789"
    out = []
    for w in weights:
        f = TTFont(FONT_DIR / f"jetbrains-mono-latin-{w}-normal.woff2", recalcTimestamp=False)
        o = subset.Options(); o.flavor = "woff2"; o.layout_features = []
        s = subset.Subsetter(o); s.populate(text=text); s.subset(f)
        b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
        out.append(f"@font-face{{font-family:'JBM';font-weight:{w};src:url(data:font/woff2;base64,"
                   f"{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}")
    return "".join(out)


BASE_CSS = f"""text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px}}
.dim{{fill:#8b949e}}.cy{{fill:{CYAN}}}.fg{{fill:#c9d1d9}}.gr{{fill:{GREEN}}}.wh{{fill:#f0fbff}}
@keyframes fadein{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes cursor-blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.ln{{animation:fadein .35s ease-out both}}
.cursor{{animation:cursor-blink 1.05s step-end infinite}}
.dot{{animation:pulse 2s ease-in-out infinite}}"""

DEFS = f"""<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>"""


def slice_svg(h, body, *, title, desc, text, top=False, bottom=False, css="", defs="", weights=(400, 700)):
    assert h % 40 == 0, h
    y0 = M if top else 0
    y1 = h - M if bottom else h
    rails = f"M{FL} {y0}V{y1}M{FR} {y0}V{y1}"
    if top:
        rails += f"M{FL} {y0}H{FR}"
    if bottom:
        rails += f"M{FL} {y1}H{FR}"
    gy0 = y0 if top else -40
    gy1 = y1 if bottom else h + 40
    glow = f"M{FL} {gy0}V{gy1}M{FR} {gy0}V{gy1}" + (f"M{FL} {y0}H{FR}" if top else "") + (f"M{FL} {y1}H{FR}" if bottom else "")
    corners = ""
    if top:
        corners += f'<path d="M{FL-7} {y0+18}V{y0-7}H{FL+18}"/><path d="M{FR-18} {y0-7}H{FR+7}V{y0+18}"/>'
    if bottom:
        corners += f'<path d="M{FL-7} {y1-18}V{y1+7}H{FL+18}"/><path d="M{FR-18} {y1+7}H{FR+7}V{y1-18}"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
{defs}
</defs>
<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="#03040a"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="url(#grid)"/>
{body}
<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
<g fill="none" stroke="{CYAN}" stroke-width="2">{corners}</g>
</svg>
'''


def heading(y, name, counter):
    return f'''<text x="{X}" y="{y}" font-weight="700" fill="{CYAN}" filter="url(#g)" opacity=".8" style="font-size:20px">~/</text>
<text x="{X}" y="{y}" font-weight="700" style="font-size:20px"><tspan class="cy">~/</tspan><tspan class="wh">{e(name)}</tspan></text>
<text x="{FR-36}" y="{y}" text-anchor="end" letter-spacing="2" fill="#6e7681" style="font-size:12px">{e(counter)}</text>
<line x1="{X}" y1="{y+14}" x2="{FR-36}" y2="{y+14}" stroke="{CYAN}" stroke-opacity=".4"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{CYAN}" stroke-width="2"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{CYAN}" stroke-width="3" filter="url(#g)"/>'''


def stagger(rows, y0, lh, delay0=0.15, step=0.12):
    out, y, i = [], y0, 0
    for r in rows:
        if r is None:
            y += 14; continue
        i += 1
        out.append(f'<g class="ln" style="animation-delay:{delay0 + i*step:.2f}s">' + r.replace("{y}", str(y)) + "</g>")
        y += lh
    return "\n".join(out), y


def up40(v):
    return int(math.ceil(v / 40) * 40)


# ─────────────────────────────── header ───────────────────────────────
def build_header():
    bar_left, bar_right = "SYS://felixmax0618-max // NODE:FELIX", "ONLINE · ALL SYSTEMS NOMINAL"
    name = "felixmax0618-max"
    lines = [
        "software engineer · engineering manager",
        "10 years of C# / .NET, back-end at heart",
        "building open-source tools under ",
    ]
    text = bar_left + bar_right + name + "$ whoami>>" + "".join(lines) + "felixmax0618-max"
    h = 360
    css = f"""@keyframes type{{from{{width:0}}}}
@keyframes flicker{{0%{{opacity:0}}10%{{opacity:1}}14%{{opacity:.2}}22%{{opacity:1}}30%{{opacity:.4}}40%,100%{{opacity:1}}}}
@keyframes gm{{0%,92%,100%{{transform:translate(0,0)}}93%{{transform:translate(5px,-1px)}}95%{{transform:translate(-3px,1px)}}97%{{transform:translate(2px,0)}}}}
@keyframes gc{{0%,92%,100%{{transform:translate(0,0)}}93%{{transform:translate(-5px,1px)}}95%{{transform:translate(4px,-1px)}}97%{{transform:translate(-2px,0)}}}}
.typing{{animation:type .7s steps(8) .3s both}}
.name{{animation:flicker .9s linear 1.1s both}}
.gm{{animation:gm 6s linear 2s infinite}}.gc{{animation:gc 6s linear 2s infinite}}"""
    defs = f"""<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".2"/></pattern>
<filter id="tglow" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="sglow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="3"/></filter>
<clipPath id="typeclip"><rect class="typing" x="{X}" y="80" width="140" height="30"/></clipPath>"""
    dotx = FR - 20 - len(bar_right) * 8.2 - 16
    rows = [
        f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[0])}</text>',
        f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[1])}</text>',
        f'<text class="fg" x="{X}" y="{{y}}"><tspan class="cy">&gt;&gt;</tspan> {e(lines[2])}<tspan class="cy" font-weight="700">felixmax0618-max</tspan></text>',
    ]
    desc_lines, _ = stagger(rows, 218, 24, delay0=1.75, step=0.25)
    body = f'''<rect x="{FL}" y="{M}" width="{FR-FL}" height="34" fill="{CYAN}" fill-opacity=".08"/>
<line x1="{FL}" y1="{M+34}" x2="{FR}" y2="{M+34}" stroke="{CYAN}" stroke-opacity=".5"/>
<text x="{FL+16}" y="{M+22}" letter-spacing="1" class="cy" style="font-size:12px">{e(bar_left)}</text>
<text x="{FR-20}" y="{M+22}" letter-spacing="1" class="dim" text-anchor="end" style="font-size:12px">{e(bar_right)}</text>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}"/>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}" filter="url(#sglow)"/>
<g clip-path="url(#typeclip)"><text x="{X}" y="102" class="dim"><tspan class="gr">$</tspan> whoami</text></g>
<g class="name" font-weight="800" letter-spacing="2" style="font-size:56px">
<text x="{X}" y="172" fill="{CYAN}" opacity=".55" filter="url(#tglow)" style="font-size:56px">{name}</text>
<g class="gm"><text x="{X+3}" y="172" fill="{MAGENTA}" opacity=".75" style="font-size:56px">{name}</text></g>
<g class="gc"><text x="{X-3}" y="172" fill="{CYAN}" opacity=".85" style="font-size:56px">{name}</text></g>
<text x="{X}" y="172" fill="#f0fbff" style="font-size:56px">{name}</text>
</g>
{desc_lines}
<g class="ln" style="animation-delay:2.8s">
<text x="{X}" y="304" class="gr">$</text>
<rect class="cursor" x="{X+18}" y="291" width="10" height="17" fill="{CYAN}"/>
<rect class="cursor" x="{X+18}" y="291" width="10" height="17" fill="{CYAN}" filter="url(#sglow)"/>
</g>
<rect x="{FL}" y="{M+35}" width="{FR-FL}" height="{h-M-35}" fill="url(#scan)"/>'''
    return slice_svg(h, body, title="felixmax0618-max",
                     desc="Software engineer and engineering manager. 10 years of C# and .NET, back-end at heart. "
                          "Building open-source tools under felixmax0618-max.",
                     text=text, top=True, css=css, defs=defs, weights=(400, 700, 800))


# ─────────────────────────────── footer ───────────────────────────────
def build_footer():
    h = 80
    text = "$ exit connection to felixmax0618-max closed. // EOF"
    body = f'''<text x="{X}" y="30" class="dim"><tspan class="gr">$</tspan> exit</text>
<text x="{X}" y="52" class="dim">connection to <tspan class="cy">felixmax0618-max</tspan> closed. <tspan fill="#484f58">// EOF</tspan></text>'''
    return slice_svg(h, body, title="End of profile", desc="Connection closed.", text=text, bottom=True)


# ────────────────────────────── projects ──────────────────────────────
HW = W // 2


def half_slice(h, side, body, *, title, desc, text, weights=(400, 700)):
    assert h % 40 == 0
    rx = FL if side == "L" else HW - M
    bx0, bx1 = (FL, HW) if side == "L" else (0, HW - M)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{HW}" height="{h}" viewBox="0 0 {HW} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
</defs>
<path d="M{rx} -40V{h+40}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="#03040a"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="url(#grid)"/>
{body}
<path d="M{rx} 0V{h}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
</svg>
'''


PROJECTS = [
    dict(slug="noterunway", name="NoteRunway", url="https://github.com/felixmax0618-max/noterunway",
         tag="HACKATHON WINNER", tagc=GREEN, stars=13, stack="Next.js · TypeScript · MCP",
         desc="AI-powered Notion workspace management: clean up and organize your workspace with deterministic scans and AI analysis."),
    dict(slug="metal-birds-watch", name="Metal Birds Watch", url="https://github.com/felixmax0618-max/metal-birds-watch",
         tag="HACKATHON WINNER", tagc=GREEN, stars=7, stack="Node.js · Leaflet · JavaScript",
         desc="Real-time notifications when planes fly over your location, with live aircraft data on an interactive map."),
    dict(slug="sunday-dev-drive", name="Sunday DEV Drive", url="https://github.com/felixmax0618-max/sunday-dev-drive",
         tag="DEV WEEKEND CHALLENGE", tagc=MAGENTA, stars=9, stack="Three.js · JavaScript · DEV API",
         desc="A synthwave drive through your DEV Community articles, with your posts lit up on neon roadside billboards."),
    dict(slug="neuralhats", name="NeuralHats", url="https://github.com/felixmax0618-max/neuralhats",
         tag="GEMMA 4 CHALLENGE", tagc=MAGENTA, stars=4, stack="React · FastAPI · Gemma 4",
         desc="Six AI personas debate any topic using the Six Thinking Hats framework. Runs fully local."),
]
CARD_H = 200


def build_projects_head():
    h = 120
    body = heading(44, "projects", "// 04") + f'''
<g class="ln" style="animation-delay:.2s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ls -l ~/projects</text></g>'''
    return slice_svg(h, body, title="Projects", desc="Projects", text="~/projects// 04$ ls -l")


def build_card(p, side, delay, stars=None):
    p = dict(p, stars=stars.get(p["slug"], p["stars"]) if stars else p["stars"])
    x0 = 52 if side == "L" else 10
    cw, y0, ch = 378, 12, 176
    pad = 18
    tx = x0 + pad
    cut = 16
    box = f"M{x0} {y0}H{x0+cw-cut}L{x0+cw} {y0+cut}V{y0+ch}H{x0+cut}L{x0} {y0+ch-cut}Z"
    lines = textwrap.wrap(p["desc"], 43)
    assert len(lines) <= 3, lines
    tag_w = len(p["tag"]) * 7.6 + 16
    title_w = len(p["name"]) * 10.2
    desc = "\n".join(f'<text x="{tx}" y="{100 + i*20}" class="fg" style="font-size:13px">{e(l)}</text>' for i, l in enumerate(lines))
    sx = x0 + cw - pad
    star = f'<path transform="translate({sx - len(str(p["stars"]))*7.2 - 20} 158) scale(.55)" d="M10 0l2.9 6.6 7.1.6-5.4 4.7 1.6 7L10 15.2 3.8 18.9l1.6-7L0 7.2l7.1-.6z" fill="#e3b341"/>'
    body = f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".035"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".4"/>
<path d="M{x0+cw-cut} {y0}L{x0+cw} {y0+cut}" stroke="{CYAN}" stroke-width="2"/>
<text x="{tx}" y="{y0+34}" font-weight="700" fill="{CYAN}" filter="url(#g)" opacity=".6" style="font-size:17px">{e(p["name"])}</text>
<text x="{tx}" y="{y0+34}" font-weight="700" class="cy" style="font-size:17px">{e(p["name"])}</text>
<path d="M{tx+title_w+11} {y0+31}l8-8M{tx+title_w+13} {y0+23}h6v6" fill="none" stroke="{CYAN}" stroke-width="1.6"/>
<rect x="{tx}" y="{y0+46}" width="{tag_w}" height="18" fill="none" stroke="{p["tagc"]}" stroke-opacity=".8"/>
<text x="{tx+8}" y="{y0+59}" letter-spacing="1" fill="{p["tagc"]}" style="font-size:11px">{e(p["tag"])}</text>
{desc}
<text x="{tx}" y="{y0+158}" class="dim" style="font-size:12px">{e(p["stack"])}</text>
{star}
<text x="{sx}" y="{y0+158}" text-anchor="end" class="dim" style="font-size:12px">{p["stars"]}</text>
</g>'''
    text = p["name"] + p["tag"] + p["desc"] + p["stack"] + str(p["stars"])
    return half_slice(CARD_H, side, body, title=p["name"],
                      desc=f'{p["name"]}: {p["desc"]} Built with {p["stack"].replace(" · ", ", ")}. {p["stars"]} stars.', text=text)


# ─────────────────────────────── stats ────────────────────────────────
AMBER, VIOLET = "#e3b341", "#bc8cff"


def fmt(n):
    return "—" if n is None else f"{n:,}"


def tile(x, y, w, h, label, value, sub, delay, pending=False):
    vc = "#484f58" if pending else CYAN
    glow = "" if pending else f'<text x="{x+16}" y="{y+50}" font-weight="700" fill="{CYAN}" filter="url(#g)" opacity=".55" style="font-size:30px">{e(value)}</text>'
    return f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{x} {y+12}V{y}H{x+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
<text x="{x+16}" y="{y+22}" letter-spacing="1.5" class="dim" style="font-size:10.5px">{e(label)}</text>
{glow}<text x="{x+16}" y="{y+50}" font-weight="700" fill="{vc}" style="font-size:30px">{e(value)}</text>
<text x="{x+16}" y="{y+h-12}" fill="#6e7681" style="font-size:12px">{e(sub)}</text>
</g>'''


def build_stats(d):
    y = datetime.date.fromisoformat(d["updated"])
    since = datetime.date.fromisoformat(d["created_at"][:10])
    yrs = (y - since).days // 365
    parts = [
        heading(44, "stats", "// 02"),
        f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> gh stats --user felixmax0618-max</text></g>',
    ]
    tw, gap, ty, th = 182, 16, 118, 92
    t1 = [
        ("TOTAL STARS", fmt(d["stars"]), f"across {d.get('repo_count', 'all')} repos" if d.get("repo_count") else "across all repos"),
        (f"CONTRIBUTIONS {d['year']}", fmt(d["contributions_year"]), f"{fmt(d['contributions_all'])} all time")
        if "contributions_year" in d else
        (f"COMMITS {d['year']}", fmt(d["commits_year"]), f"{fmt(d['commits_all'])} all time"),
        ("PULL REQUESTS", fmt(d["prs"]), f"{fmt(d['prs_merged'])} merged"),
        ("CURRENT STREAK", f"{d['streak_current']}d", f"longest: {d['streak_longest']} days"),
    ]
    for i, (lab, val, sub) in enumerate(t1):
        parts.append(tile(X + i * (tw + gap), ty, tw, th, lab, val, sub, .25 + i * .08))
    ry, rh = ty + th + 16, 150
    lw = 300
    kv = [
        ("followers", fmt(d["followers"])),
        ("forks", fmt(d["forks"])),
        ("member since", f"{since:%b %Y} ({yrs}y)"),
        ("hackathon wins", f"{d['hackathon_wins']} ★"),
    ]
    rows = "\n".join(
        f'<text x="{X+16}" y="{ry+38+i*28}" xml:space="preserve"><tspan class="cy">{e(k)}</tspan><tspan class="dim">{"." * (16 - len(k))}</tspan> <tspan class="fg">{e(v)}</tspan></text>'
        for i, (k, v) in enumerate(kv)
    )
    parts.append(f'''<g class="ln" style="animation-delay:.6s">
<rect x="{X}" y="{ry}" width="{lw}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{X} {ry+12}V{ry}H{X+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
{rows}
</g>''')
    lx = X + lw + gap
    lwid = (FR - 36) - lx
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs)
    top = langs[:5]
    other = total - sum(v for _, v in top)
    items = [(k, v / total) for k, v in top] + ([("Other", other / total)] if other else [])
    cols = [CYAN, MAGENTA, GREEN, AMBER, VIOLET, "#6e7681"]
    bx, by, bw = lx + 16, ry + 42, lwid - 32
    segs, cx = [], bx
    for (k, p), c in zip(items, cols):
        w = bw * p
        segs.append(f'<rect x="{cx:.1f}" y="{by}" width="{max(w-2,1):.1f}" height="8" fill="{c}"/>')
        segs.append(f'<rect x="{cx:.1f}" y="{by}" width="{max(w-2,1):.1f}" height="8" fill="{c}" filter="url(#g)" opacity=".6"/>')
        cx += w
    legend = []
    for i, ((k, p), c) in enumerate(zip(items, cols)):
        col, row = i % 2, i // 2
        lxx = bx + col * (bw / 2)
        lyy = by + 36 + row * 26
        legend.append(
            f'<rect x="{lxx}" y="{lyy-9}" width="9" height="9" fill="{c}"/>'
            f'<text x="{lxx+18}" y="{lyy}" class="fg" style="font-size:13px">{e(k)}</text>'
            f'<text x="{lxx + bw/2 - 24}" y="{lyy}" text-anchor="end" class="dim" style="font-size:13px">{p*100:.1f}%</text>'
        )
    parts.append(f'''<g class="ln" style="animation-delay:.7s">
<rect x="{lx}" y="{ry}" width="{lwid}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{lx} {ry+12}V{ry}H{lx+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
<text x="{lx+16}" y="{ry+24}" letter-spacing="1.5" class="dim" style="font-size:10.5px">TOP LANGUAGES</text>
<rect x="{bx}" y="{by}" width="{bw}" height="8" fill="#11161d"/>
{"".join(segs)}
{"".join(legend)}
</g>''')
    dv = d.get("dev") or {}
    t3 = [
        (lab, dv.get(k))
        for lab, k in (
            ("ARTICLES", "articles"),
            ("REACTIONS", "reactions"),
            ("COMMENTS", "comments"),
            ("VIEWS", "views"),
            ("DEV FOLLOWERS", "followers"),
        )
    ]
    t3 = [(lab, v) for lab, v in t3 if v is not None]
    fy = ry + rh + 30
    if t3:
        dy = ry + rh + 34
        parts.append(f'<g class="ln" style="animation-delay:.8s"><text x="{X}" y="{dy}" class="dim"><tspan class="gr">$</tspan> dev stats --user felixmax0618-max</text></g>')
        n = len(t3)
        dw = (FR - 36 - X - (n - 1) * 12) / n
        for i, (lab, val) in enumerate(t3):
            parts.append(tile(X + i * (dw + 12), dy + 16, dw, 76, lab, fmt(val), "", .9 + i * .06))
        fy = dy + 16 + 76 + 30
    parts.append(f'<text x="{FR-36}" y="{fy}" text-anchor="end" fill="#484f58" style="font-size:11px">// last sync {d["updated"]}</text>')
    h = up40(fy + 16)
    text = re.sub(r"<[^>]+>", "", "~/stats// 02$ gh stats --user felixmax0618-max dev stats" + "".join(parts)) + "0123456789,—%.★()d"
    activity = (
        f"{d['contributions_year']} contributions in {d['year']}, {d['contributions_all']} all time"
        if "contributions_year" in d
        else f"{d['commits_year']} commits in {d['year']}, {d['commits_all']} all time"
    )
    desc = (
        f"GitHub stats: {d['stars']} total stars; {activity}; "
        f"{d['prs']} pull requests ({d['prs_merged']} merged); current streak {d['streak_current']} days, longest {d['streak_longest']}; "
        f"{d['followers']} followers; {d['forks']} forks; member since {since:%B %Y}; {d['hackathon_wins']} hackathon wins. "
        "Top languages: " + ", ".join(f"{k} {p*100:.1f}%" for k, p in items) + "."
        + ("" if not t3 else " DEV Community: " + ", ".join(f"{fmt(v)} {lab.lower()}" for lab, v in t3) + ".")
    )
    return slice_svg(h, "\n".join(parts), title="Stats", desc=desc, text=html.unescape(text))


# ─────────────────────────────── stack ────────────────────────────────
STACK = [
    ("languages", ["C#", "Java", "TypeScript", "JavaScript", "Python"]),
    ("frameworks", [".NET", "Node.js", "FastAPI"]),
    ("databases", ["PostgreSQL", "MS SQL", "MySQL", "Redis", "MongoDB"]),
    ("cloud", ["AWS", "Azure"]),
    ("front-end", ["React", "Next.js", "Three.js", "Tailwind CSS"]),
]


def build_stack():
    parts = [
        heading(44, "stack", "// 05"),
        f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> scan --loadout --top-level</text></g>',
    ]
    y, rowh = 126, 44
    cw = 0.6 * 13
    for r, (cat, items) in enumerate(STACK):
        parts.append(f'<g class="ln" style="animation-delay:{.25 + r*.1:.2f}s">')
        parts.append(f'<text x="{X}" y="{y+20}" class="dim" style="font-size:13px">{e(cat)}</text>')
        parts.append(f'<text x="{X+104}" y="{y+20}" class="cy" style="font-size:13px">›</text>')
        x = X + 124
        for it in items:
            w = len(it) * cw + 26
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="30" fill="{CYAN}" fill-opacity=".06" stroke="{CYAN}" stroke-opacity=".55"/>')
            parts.append(f'<path d="M{x:.1f} {y+8}V{y}H{x+8:.1f}" fill="none" stroke="{CYAN}" stroke-width="2"/>')
            parts.append(f'<text x="{x+13:.1f}" y="{y+20}" font-weight="700" class="cy" style="font-size:13px">{e(it)}</text>')
            x += w + 10
        parts.append("</g>")
        y += rowh
    h = up40(y + 10)
    text = "~/stack// 05$ scan --loadout --top-level›" + "".join(c + "".join(i) for c, i in STACK)
    desc = "Tech stack. " + " ".join(f"{c}: {', '.join(i)}." for c, i in STACK)
    return slice_svg(h, "\n".join(parts), title="Tech stack", desc=desc, text=text)


# ─────────────────────────────── writing ──────────────────────────────
HEART = "M8 14.2 6.9 13.2C3 9.7.5 7.4.5 4.6.5 2.3 2.3.5 4.6.5c1.3 0 2.5.6 3.4 1.6C8.9 1.1 10.1.5 11.4.5c2.3 0 4.1 1.8 4.1 4.1 0 2.8-2.5 5.1-6.4 8.6z"
BUBBLE = "M1.5 1.5h13v9h-7l-3.5 3v-3h-2.5z"


def build_writing_head():
    body = heading(44, "writing", "// 06") + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> tail -n 5 ~/dev.to/posts.log <tspan fill="#484f58"># auto-updated</tspan></text></g>'''
    return slice_svg(120, body, title="Writing", desc="Latest articles on DEV Community",
                     text="~/writing// 06$ tail -n 5 ~/dev.to/posts.log # auto-updated")


def build_article_row(a, i):
    date = a["published_at"][:10]
    title = a["title"]
    maxc = 58
    shown = title if len(title) <= maxc else title[:maxc - 1].rstrip(" .,:;") + "…"
    tx = X + 112
    rx = FR - 36
    rc, cc = str(a["reactions"]), str(a["comments"])
    ax = rx - 10
    cx_num = ax - 18
    cx_icon = cx_num - 3 * 7.8 - 22
    rx_num = cx_icon - 16
    rx_icon = rx_num - 3 * 7.8 - 22
    body = f'''<g class="ln" style="animation-delay:{.2 + i*.08:.2f}s">
<rect x="{X-10}" y="4" width="{rx - X + 20}" height="32" fill="{CYAN}" fill-opacity="{'.04' if i % 2 == 0 else '0'}"/>
<text x="{X}" y="25" class="dim" style="font-size:13px">{date}</text>
<text x="{X+94}" y="25" class="cy" style="font-size:13px">›</text>
<text x="{tx}" y="25" class="fg" style="font-size:14px">{e(shown)}</text>
<path transform="translate({rx_icon:.1f} 13) scale(.8)" d="{HEART}" fill="{MAGENTA}"/>
<text x="{rx_num:.1f}" y="25" text-anchor="end" class="dim" style="font-size:13px">{rc}</text>
<path transform="translate({cx_icon:.1f} 13) scale(.8)" d="{BUBBLE}" fill="none" stroke="{CYAN}" stroke-width="1.5" stroke-linejoin="round"/>
<text x="{cx_num:.1f}" y="25" text-anchor="end" class="dim" style="font-size:13px">{cc}</text>
<path d="M{ax-6} 25l8-8M{ax-4} 17h6v6" fill="none" stroke="{CYAN}" stroke-width="1.5"/>
</g>'''
    text = date + "›" + shown + rc + cc
    return slice_svg(40, body, title=title,
                     desc=f"{title}. Published {date}. {rc} reactions, {cc} comments.", text=text)


def build_writing_more():
    body = f'''<g class="ln" style="animation-delay:.7s">
<text x="{X}" y="26" style="font-size:13px"><tspan class="gr">&gt;&gt;</tspan><tspan class="cy"> read all articles on DEV Community</tspan></text>
<path d="M{X+298} 26l8-8M{X+300} 18h6v6" fill="none" stroke="{CYAN}" stroke-width="1.5"/>
</g>'''
    return slice_svg(40, body, title="All articles", desc="Read all articles on DEV Community",
                     text=">> read all articles on DEV Community")


# ──────────────────────────────── links ───────────────────────────────
LINKS = [
    ("devdotto", "DEV", "@felixmax0618-max", "https://dev.to/felixmax0618-max"),
    ("discord", "Discord", "say hi", "https://discord.com/users/571315867426488330"),
]
ICONS = json.load(open(HERE / "icons.json"))
SEG = W // len(LINKS)
BTN_W = 220


def icon_markup(key, x, y, size=18):
    d = ICONS[key]
    return f'<path transform="translate({x} {y}) scale({size/24})" d="{d}" fill="{CYAN}"/>'


def build_links_head():
    body = heading(44, "links", "// 01") + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ping felixmax0618-max --all-channels</text></g>'''
    return slice_svg(120, body, title="Links", desc="Where to find me", text="~/links// 01$ ping felixmax0618-max --all-channels")


def build_link_button(k):
    key, label, handle, url = LINKS[k]
    h = 80
    x0 = SEG * k
    first, last = k == 0, k == len(LINKS) - 1
    bg0 = FL - x0 if first else 0
    bg1 = FR - x0 if last else SEG
    rails = (f"M{FL - x0} 0V{h}" if first else "") + (f"M{FR - x0} 0V{h}" if last else "")
    glow = (f"M{FL - x0} -40V{h+40}" if first else "") + (f"M{FR - x0} -40V{h+40}" if last else "")
    lx = (SEG - BTN_W) // 2 + (DISCORD_OFFSET_X if key == "discord" else 0)
    by, bh, cut = 12 + (DISCORD_OFFSET_Y if key == "discord" else 0), 56, 12
    box = f"M{lx} {by}H{lx+BTN_W-cut}L{lx+BTN_W} {by+cut}V{by+bh}H{lx}Z"
    text = label + handle
    body = f'''<g class="ln" style="animation-delay:{.25 + k*.08:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".05"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".55"/>
<path d="M{lx+BTN_W-cut} {by}L{lx+BTN_W} {by+cut}" stroke="{CYAN}" stroke-width="2"/>
<g filter="url(#g)" opacity=".5">{icon_markup(key, lx+12, by+11)}</g>
{icon_markup(key, lx+12, by+11)}
<text x="{lx+38}" y="{by+25}" font-weight="700" class="cy" style="font-size:13px">{e(label)}</text>
<text x="{lx+12}" y="{by+46}" class="dim" style="font-size:10px">{e(handle)}</text>
</g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{SEG}" height="{h}" viewBox="0 0 {SEG} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(label)}</title>
<desc id="d">{e(label)}: {e(url)}</desc>
<style>
{faces(text + visible(body))}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<pattern id="grid" x="{(-x0) % 40}" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>
</defs>
{f'<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>' if glow else ""}
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="#03040a"/>
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="url(#grid)"/>
{body}
{f'<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>' if rails else ""}
</svg>
'''


# ─────────────────────────── contribution city ────────────────────────
CITY_TW, CITY_TH = 25, 12.5
CITY_OX, CITY_OY = 152.5, 262
CITY_HMAX = 118
ROOFS = ["#0c2d6b", "#1554c0", "#2f81f7", "#1fd5ff"]
WIN_ON, WIN_ON_SIDE, WIN_OFF = "#7df9ff", "#4cc9f0", "#111827"


def _shade(hexc, f):
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))


def _p(x, y):
    return f"{x:.1f},{y:.1f}"


def _rng(seed):
    state = int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16)
    while True:
        state = (state * 6364136223846793005 + 1442695040888963407) % 2**64
        yield (state >> 11) / 2**53


def _levels(counts):
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return [1, 1, 1]
    q = lambda f: nz[min(len(nz) - 1, int(len(nz) * f))]
    return [q(.25), q(.5), q(.75)]


def build_city(calendar, updated):
    days = [(datetime.date.fromisoformat(d), n) for d, n in calendar]
    counts = [n for _, n in days]
    total, peak = sum(counts), max(counts) if counts else 0
    lv = _levels(counts)
    rnd = _rng(f"{updated}-{total}")
    start = days[0][0]

    cells = []
    for d, n in days:
        idx = (d - start).days
        cells.append((idx // 7, (d.weekday() + 1) % 7, n))

    polys = []
    for c, r, n in cells:
        if n <= 0:
            continue
        lvl = 0 if n < lv[0] else (1 if n < lv[1] else (2 if n < lv[2] else 3))
        bh = max(8, min(CITY_HMAX, int((n / max(peak, 1)) * CITY_HMAX)))
        cx = CITY_OX + (c - r) * (CITY_TW / 2)
        cy = CITY_OY + (c + r) * (CITY_TH / 2)
        roof_c = ROOFS[lvl]
        left_c = _shade(roof_c, 0.72)
        right_c = _shade(roof_c, 0.52)

        top_pts = [
            _p(cx, cy - bh - CITY_TH / 2),
            _p(cx + CITY_TW / 2, cy - bh),
            _p(cx, cy - bh + CITY_TH / 2),
            _p(cx - CITY_TW / 2, cy - bh),
        ]
        left_pts = [
            _p(cx - CITY_TW / 2, cy - bh),
            _p(cx, cy - bh + CITY_TH / 2),
            _p(cx, cy + CITY_TH / 2),
            _p(cx - CITY_TW / 2, cy),
        ]
        right_pts = [
            _p(cx, cy - bh + CITY_TH / 2),
            _p(cx + CITY_TW / 2, cy - bh),
            _p(cx + CITY_TW / 2, cy),
            _p(cx, cy + CITY_TH / 2),
        ]
        polys.append(f'<polygon points="{" ".join(left_pts)}" fill="{left_c}"/>')
        polys.append(f'<polygon points="{" ".join(right_pts)}" fill="{right_c}"/>')
        polys.append(f'<polygon points="{" ".join(top_pts)}" fill="{roof_c}"/>')
        if next(rnd) > 0.65:
            polys.append(f'<circle cx="{cx:.1f}" cy="{cy - bh:.1f}" r="1.5" fill="{WIN_ON}"/>')

    body = heading(44, "city", "// 03") + "\n" + "\n".join(polys)
    h = 400
    text = f"~/city// 03 {total} contributions peak {peak}"
    return slice_svg(h, body, title="Contribution City",
                     desc=f"Contribution city: {total} contributions, peak {peak}.", text=text)


# ───────────────────────────────── main ────────────────────────────────
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "header.svg").write_text(build_header(), encoding="utf-8")
    (OUT / "footer.svg").write_text(build_footer(), encoding="utf-8")
    (OUT / "stack.svg").write_text(build_stack(), encoding="utf-8")
    (OUT / "projects.svg").write_text(build_projects_head(), encoding="utf-8")
    (OUT / "links.svg").write_text(build_links_head(), encoding="utf-8")
    for k in range(len(LINKS)):
        p = OUT / "links" / f"{LINKS[k][0]}.svg"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(build_link_button(k), encoding="utf-8")

    stats_path = DATA / "stats.json"
    if stats_path.exists():
        stats_data = json.loads(stats_path.read_text(encoding="utf-8"))
        (OUT / "stats.svg").write_text(build_stats(stats_data), encoding="utf-8")
        city_path = OUT / "contribution-city.svg"
        if "calendar" in stats_data and not city_path.exists():
            city_path.write_text(
                build_city(stats_data["calendar"], stats_data.get("updated", "")),
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
```[cite: 2]