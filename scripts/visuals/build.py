"""Build codelegate's README and marketing images from the design system tokens.

    python3 scripts/visuals/build.py            # writes docs/images/*.svg
    python3 scripts/visuals/build.py --preview /tmp/previews   # also 2x PNG previews (needs Chrome)
    python3 scripts/visuals/build.py --social   # also docs/images/social.png for GitHub's social preview

Every image uses the light theme (the brand's choice for all visuals; pass --theme dark to try the other). Text is set in Geist, subset and
embedded in each SVG, so images look the same on GitHub, on phones and in social posts.
Needs: fonttools, brotli (pip install fonttools brotli). Geist is under the SIL OFL (fonts/OFL.txt).
"""

import base64
import io
import os
import re
import subprocess
import sys
from xml.sax.saxutils import escape

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'docs', 'images')
FONT_FILES = {
    ('sans', 400): 'Geist-Regular.ttf',
    ('sans', 600): 'Geist-SemiBold.ttf',
    ('mono', 400): 'GeistMono-Regular.ttf',
}

# Design system tokens (codelegate design system, tokens.json)
THEMES = {
    'light': {
        'surface': '#fafaf8', 'surface-raised': '#ffffff', 'line': '#e4e3de', 'ink': '#16171a', 'ink-muted': '#5d6068',
        'accent': '#c2410c', 'on-accent': '#ffffff', 'agent-a': '#0f766e', 'agent-a-soft': '#e3f2ef',
        'agent-b': '#4338ca', 'agent-b-soft': '#ecebfa', 'verified': '#15803d', 'unverified': '#a35200',
    },
    'dark': {
        'surface': '#0e0f11', 'surface-raised': '#17191c', 'line': '#2b2e33', 'ink': '#f1f0ec', 'ink-muted': '#a3a6ad',
        'accent': '#ff7a33', 'on-accent': '#16171a', 'agent-a': '#2dd4bf', 'agent-a-soft': '#11302c',
        'agent-b': '#a5b4fc', 'agent-b-soft': '#1e1f3d', 'verified': '#4ade80', 'unverified': '#fbbf24',
    },
}

_fonts = {}


def font(family, weight):
    key = (family, weight)
    if key not in _fonts:
        _fonts[key] = TTFont(os.path.join(HERE, 'fonts', FONT_FILES[key]))
    return _fonts[key]


def measure(text, size, weight=400, family='sans'):
    f = font(family, weight)
    cmap, hmtx, upm = f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[ord('?')])][0] for c in text) * size / upm


class Svg:
    """Collects elements and the characters used per font, then embeds subset fonts."""

    def __init__(self, w, h, theme, title, desc, card=True):
        self.w, self.h, self.t, self.card = w, h, THEMES[theme], card
        self.title, self.desc = title, desc
        self.body = []
        self.used = {k: set() for k in FONT_FILES}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, size, color, weight=400, anchor='start', family='sans', spacing=0, maxw=None):
        self.used[(family, weight)].update(s)
        if maxw is not None and measure(s, size, weight, family) > maxw:
            raise ValueError(f'{self.title}: "{s}" is {measure(s, size, weight, family):.0f}px, room for {maxw:.0f}px')
        fam = 'G' if family == 'sans' else 'GM'
        ls = f' letter-spacing="{spacing}"' if spacing else ''
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{self.t[color]}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')

    def render(self):
        faces = []
        for (family, weight), chars in self.used.items():
            if not chars:
                continue
            ft = TTFont(os.path.join(HERE, 'fonts', FONT_FILES[(family, weight)]))
            opts = Options()
            opts.flavor = 'woff2'
            opts.layout_features = ['kern', 'liga']
            sub = Subsetter(opts)
            sub.populate(text=''.join(sorted(chars)) + ' ')
            sub.subset(ft)
            buf = io.BytesIO()
            ft.flavor = 'woff2'
            ft.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            fam = 'G' if family == 'sans' else 'GM'
            faces.append(f"@font-face{{font-family:{fam};font-weight:{weight};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        t = self.t
        markers = ''.join(
            f'<marker id="h-{name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
            f'<path d="M2 1L8 5L2 9" fill="none" stroke="{t[name]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></marker>'
            for name in ('ink-muted', 'accent', 'agent-a', 'agent-b'))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>'
                f'<defs><style>{"".join(faces)}</style>{markers}</defs>'
                + (f'<rect width="{self.w}" height="{self.h}" rx="16" fill="{t["surface"]}" stroke="{t["line"]}" stroke-width="1"/>' if self.card
                 else f'<rect width="{self.w}" height="{self.h}" fill="{t["surface"]}"/>')
                + ''.join(self.body) + '</svg>')


# ---------------------------------------------------------------------------
# Parts (the design system's diagram grammar)
# ---------------------------------------------------------------------------
ICONS = {
    'chat': 'M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z',
    'cloud': 'M17.5 19H8a6 6 0 1 1 1.2-11.9A5 5 0 0 1 19 9a5 5 0 0 1-1.5 10z',
    'code': 'M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 4l-3 16',
    'db': 'M4 5c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
    'check': 'M20 6 9 17l-5-5',
    'alert': 'M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z',
    'layers': 'M12 2 2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5',
    'list': 'M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01',
    'file': 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6',
    'bell': 'M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.9 1.9 0 0 0 3.4 0',
}


LOGOS = {'claude', 'grokbot', 'chatgpt'}  # official icons in logos/, used only to name the agent they belong to


def logo(s, name, x, y, size):
    s.clips = getattr(s, 'clips', 0) + 1
    cid = f'lg{s.clips}'
    with open(os.path.join(HERE, 'logos', f'{name}.png'), 'rb') as f:
        b64 = base64.b64encode(f.read()).decode()
    r = size * 0.22
    s.add(f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="{r:.1f}"/></clipPath>'
          f'<image href="data:image/png;base64,{b64}" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" clip-path="url(#{cid})"/>')


def icon(s, name, x, y, size, color, width=1.6):
    if name in LOGOS:
        return logo(s, name, x, y, size)
    k = size / 24
    s.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" fill="none" stroke="{s.t[color]}" stroke-width="{width / k:.2f}" '
          f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[name]}"/></g>')


def node(s, x, y, w, h, role, title, sub=None, ico=None, ts=18, ss=14, r=12):
    """Agent node (role 'a' or 'b') or neutral node ('n')."""
    fill, stroke, icol = {
        'a': ('agent-a-soft', 'agent-a', 'agent-a'),
        'b': ('agent-b-soft', 'agent-b', 'agent-b'),
        'n': ('surface-raised', 'line', 'ink'),
    }[role]
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{s.t[fill]}" stroke="{s.t[stroke]}" stroke-width="1.2"/>')
    pad = ts * 0.9
    tx = x + pad
    if ico:
        isz = ts * 1.35
        icon(s, ico, x + pad, y + h / 2 - isz / 2, isz, icol)
        tx = x + pad + isz + ts * 0.6
    room = x + w - pad * 0.8 - tx
    if sub:
        s.text(tx, y + h / 2 - ss * 0.15, title, ts, 'ink', 600, maxw=room)
        s.text(tx, y + h / 2 + ss * 1.15, sub, ss, 'ink-muted', maxw=room)
    else:
        s.text(tx, y + h / 2 + ts * 0.36, title, ts, 'ink', 600, maxw=room)


def pill(s, x, y, w, h, title, sub=None, ts=18, ss=14):
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{s.t["surface-raised"]}" stroke="{s.t["ink"]}" stroke-width="1.4"/>')
    isz = ts * 1.3
    tw = max(measure(title, ts, 600), measure(sub, ss) if sub else 0)
    gx = x + w / 2 - (isz + ts * 0.55 + tw) / 2
    icon(s, 'db', gx, y + h / 2 - isz / 2, isz, 'ink')
    tx = gx + isz + ts * 0.55
    if sub:
        s.text(tx, y + h / 2 - ss * 0.15, title, ts, 'ink', 600)
        s.text(tx, y + h / 2 + ss * 1.15, sub, ss, 'ink-muted')
    else:
        s.text(tx, y + h / 2 + ts * 0.36, title, ts, 'ink', 600)


def line(s, d, kind, width=2.4, head=True, start_head=False):
    color = {'tool': 'ink-muted', 'wake': 'accent', 'result-a': 'agent-a', 'result-b': 'agent-b'}[kind]
    dash = ' stroke-dasharray="7 7"' if kind == 'wake' else ''
    me = f' marker-end="url(#h-{color})"' if head else ''
    ms = f' marker-start="url(#h-{color})"' if start_head else ''
    s.add(f'<path d="{d}" fill="none" stroke="{s.t[color]}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{dash}{me}{ms}/>')


def badge(s, x, y, kind, size=14):
    color, ico, word = ('verified', 'check', 'Verified') if kind == 'ok' else ('unverified', 'alert', 'Unverified')
    isz = size * 1.1
    w = size * 0.75 + isz + size * 0.4 + measure(word, size, 600) + size * 0.75
    h = size * 2.1
    s.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{s.t["surface-raised"]}" stroke="{s.t[color]}" stroke-width="1.2"/>')
    icon(s, ico, x + size * 0.75, y + h / 2 - isz / 2, isz, color, 2)
    s.text(x + size * 0.75 + isz + size * 0.4, y + h / 2 + size * 0.36, word, size, color, 600)
    return w


def disc(s, cx, cy, r, n, size):
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{s.t["ink"]}"/>')
    s.text(cx, cy + size * 0.36, str(n), size, 'surface', 600, 'middle')


def dots(s, x0, y0, x1, y1, pitch=16, r=1.3):
    out = []
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            out.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>')
            x += pitch
        y += pitch
    s.add(f'<g fill="{s.t["line"]}">{"".join(out)}</g>')


def legend(s, x, y, items, size=14):
    for i, (kind, label) in enumerate(items):
        yy = y + i * size * 1.9
        line(s, f'M{x} {yy} L{x + 34} {yy}', kind, 2.2, head=True)
        s.text(x + 46, yy + size * 0.36, label, size, 'ink-muted')


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------
def mcp_pill(s, cx, cy, w, h, title='codelegate', sub='MCP server', ts=20, ss=14):
    pill(s, cx - w / 2, cy - h / 2, w, h, title, sub, ts, ss)


def hero(theme):
    W, H = 600, 400
    s = Svg(W, H, theme, 'codelegate: let each AI agent do what it is best at',
            'Claude, which plans and writes, hands GrokBot, which works through websites, a task with its full context through the codelegate '
            'MCP server, and gets back a result marked verified.')
    s.text(W / 2, 58, 'Let each AI agent do what it’s best at', 30, 'ink', 600, 'middle', spacing=-0.5, maxw=W - 40)
    dots(s, 24, 96, W - 24, H - 24, 20, 1.2)
    node(s, 24, 154, 176, 88, 'a', 'Claude', 'plans, writes', 'claude', 21, 14.5)
    node(s, W - 200, 154, 176, 88, 'b', 'GrokBot', 'works the web', 'grokbot', 21, 14.5)
    mcp_pill(s, W / 2, 198, 164, 64, 'codelegate', 'MCP server', 18, 14)
    line(s, f'M204 198 L{W / 2 - 88} 198', 'wake', 2.6)
    line(s, f'M{W / 2 + 86} 198 L{W - 206} 198', 'wake', 2.6)
    s.text(W / 2, 144, 'task + full context', 18, 'accent', 600, 'middle')
    line(s, f'M{W - 112} 248 C {W - 112} 300, 112 300, 112 252', 'result-b', 2.6)
    w = 17 * 0.75 + 17 * 1.1 + 17 * 0.4 + measure('Verified', 17, 600) + 17 * 0.75
    badge(s, W / 2 - w / 2, 310, 'ok', 17)
    s.text(W / 2, 374, 'result + what was checked', 18, 'ink-muted', 400, 'middle')
    return s


def mini_agent(s, cx, y, role, name, lg):
    fill, stroke = {'a': ('agent-a-soft', 'agent-a'), 'b': ('agent-b-soft', 'agent-b')}[role]
    s.add(f'<rect x="{cx - 42}" y="{y}" width="84" height="96" rx="14" fill="{s.t[fill]}" stroke="{s.t[stroke]}" stroke-width="1.2"/>')
    logo(s, lg, cx - 20, y + 14, 40)
    s.text(cx, y + 78, name, 15, 'ink', 600, 'middle', maxw=78)


def before_after(theme):
    W, H = 390, 640
    s = Svg(W, H, theme, 'Before and after codelegate',
            'Before: you carry every message between Claude and GrokBot, copying, pasting and explaining again; nine trips and 75 minutes for one '
            'job. After: Claude hands the task to GrokBot through the codelegate MCP server with its full context; you send one message.')
    s.text(24, 44, 'Stop being the messenger', 26, 'ink', 600, maxw=W - 48)
    s.text(24, 72, 'between your AI agents.', 15, 'ink-muted')
    cxs = [62, 195, 328]
    for top, label, chip in ((100, 'BEFORE', 'ink'), (366, 'AFTER', 'accent')):
        s.add(f'<rect x="12" y="{top}" width="366" height="{248}" rx="18" fill="{s.t["surface-raised"]}" stroke="{s.t["line"]}" stroke-width="1.2"/>')
        cw = measure(label, 12, 600) + 22
        s.add(f'<rect x="28" y="{top + 16}" width="{cw:.1f}" height="24" rx="12" fill="{s.t[chip]}"/>')
        s.text(28 + cw / 2, top + 32, label, 12, 'surface' if chip == 'ink' else 'on-accent', 600, 'middle', spacing=1)
    # before: you in the middle
    y = 160
    mini_agent(s, cxs[0], y, 'a', 'Claude', 'claude')
    mini_agent(s, cxs[2], y, 'b', 'GrokBot', 'grokbot')
    s.add(f'<circle cx="{cxs[1]}" cy="{y + 40}" r="30" fill="{s.t["ink"]}"/>')
    s.text(cxs[1], y + 46, 'You', 16, 'surface', 600, 'middle')
    s.text(cxs[1], y + 92, 'copy, paste,', 13, 'ink-muted', 400, 'middle')
    s.text(cxs[1], y + 108, 'explain again', 13, 'ink-muted', 400, 'middle')
    for x0, x1 in ((cxs[0] + 46, cxs[1] - 36), (cxs[1] + 36, cxs[2] - 46)):
        s.add(f'<path d="M{x0} {y + 40} L{x1} {y + 40}" stroke="{s.t["ink-muted"]}" stroke-width="2" stroke-dasharray="4 5" '
              f'marker-end="url(#h-ink-muted)" marker-start="url(#h-ink-muted)" fill="none"/>')
    s.text(195, 318, 'Every question goes through you', 15, 'ink', 600, 'middle', maxw=340)
    s.text(195, 338, '9 trips · 75 minutes · for one job', 13, 'ink-muted', 400, 'middle')
    # after: codelegate in the middle
    y = 426
    mini_agent(s, cxs[0], y, 'a', 'Claude', 'claude')
    mini_agent(s, cxs[2], y, 'b', 'GrokBot', 'grokbot')
    mcp_pill(s, cxs[1], y + 40, 128, 56, 'codelegate', 'MCP server', 14, 11)
    line(s, f'M{cxs[0] + 46} {y + 40} L{cxs[1] - 68} {y + 40}', 'wake', 2.4)
    line(s, f'M{cxs[1] + 68} {y + 40} L{cxs[2] - 46} {y + 40}', 'wake', 2.4)
    s.text(cxs[1], y + 92, 'task + context', 13, 'accent', 600, 'middle')
    s.text(195, 584, 'You send one message', 15, 'ink', 600, 'middle', maxw=340)
    s.text(195, 604, 'The agents hand work to each other', 13, 'ink-muted', 400, 'middle')
    return s


def how_it_works(theme):
    W, H = 390, 640
    s = Svg(W, H, theme, 'How codelegate works',
            'Claude, Cursor and GrokBot each connect to the codelegate MCP server with their own key. The server keeps workstreams, tasks and files '
            'in your Supabase project, and wakes a GrokBot by webhook only for urgent tasks.')
    s.text(24, 44, 'How it works', 26, 'ink', 600)
    s.text(24, 72, 'Each agent connects with its own key.', 15, 'ink-muted')
    nw, ny, nh = 104, 100, 76
    xs = [24, 143, 262]
    node(s, xs[0], ny, nw, nh, 'a', 'Claude', None, None, 16)
    node(s, xs[1], ny, nw, nh, 'n', 'Cursor', None, None, 16)
    node(s, xs[2], ny, nw, nh, 'b', 'GrokBot', None, None, 16)
    for x, nm in zip(xs, ['claude', 'code', 'grokbot']):
        icon(s, nm, x + nw - 32, ny + 10, 22, 'ink')
    for x in xs:
        s.text(x + 14, ny + nh - 16, 'own key', 13, 'ink-muted')
    for x in xs[:2]:
        line(s, f'M{x + nw / 2} {ny + nh + 6} L{x + nw / 2} 236', 'tool', 2.2, head=True, start_head=True)
    line(s, f'M{xs[2] + 40} {ny + nh + 6} L{xs[2] + 40} 236', 'tool', 2.2, head=True, start_head=True)
    pill(s, 24, 244, 342, 68, 'codelegate MCP server', 'Supabase Edge Function', 18, 13)
    line(s, f'M{xs[2] + 78} 238 L{xs[2] + 78} {ny + nh + 8}', 'wake', 2.4)
    s.add(f'<rect x="24" y="352" width="342" height="214" rx="20" fill="none" stroke="{s.t["line"]}" stroke-width="1.4" stroke-dasharray="6 5"/>')
    s.text(42, 380, 'Your free Supabase project', 14, 'ink-muted', 600)
    line(s, 'M195 316 L195 348', 'tool', 2.2)
    rows = [('layers', 'Workstreams', 'summaries, decisions'),
            ('list', 'Tasks', 'handoffs and results'),
            ('file', 'Files', 'private links')]
    for i, (ic, t, sub) in enumerate(rows):
        y = 396 + i * 54
        s.add(f'<rect x="42" y="{y}" width="306" height="44" rx="10" fill="{s.t["surface-raised"]}" stroke="{s.t["line"]}" stroke-width="1.2"/>')
        icon(s, ic, 56, y + 12, 20, 'ink')
        s.text(88, y + 28, t, 16, 'ink', 600)
        s.text(88 + measure(t, 16, 600) + 10, y + 28, sub, 13, 'ink-muted', maxw=348 - 12 - (88 + measure(t, 16, 600) + 10))
    legend(s, 26, 596, [('tool', 'MCP tool calls, each with its own key'), ('wake', 'wake-up webhook (GrokBot), urgent tasks')], 13)
    return s


def flow(theme, title, subtitle, desc, steps, badge_on_last=True):
    """A vertical, numbered handoff story. Step roles: a / b (agent colours), w (wake-up), q (waiting)."""
    W = 390
    top, ch, gap = 96, 82, 26
    H = top + len(steps) * ch + (len(steps) - 1) * gap + 40
    s = Svg(W, H, theme, title, desc)
    s.text(24, 44, title, 24, 'ink', 600, maxw=W - 48)
    s.text(24, 72, subtitle, 15, 'ink-muted', maxw=W - 48)
    for i, (role, t, sub, ic) in enumerate(steps):
        y = top + i * (ch + gap)
        fill, stroke = {'a': ('agent-a-soft', 'agent-a'), 'b': ('agent-b-soft', 'agent-b'),
                        'w': ('surface-raised', 'accent'), 'q': ('surface-raised', 'line')}[role]
        dash = ' stroke-dasharray="6 5"' if role in 'wq' else ''
        s.add(f'<rect x="64" y="{y}" width="302" height="{ch}" rx="12" fill="{s.t[fill]}" stroke="{s.t[stroke]}" stroke-width="1.3"{dash}/>')
        disc(s, 36, y + ch / 2, 14, i + 1, 14)
        ic = {'chat': 'claude', 'cloud': 'grokbot'}.get(ic, ic)
        icon(s, ic, 80, y + 18 - (1 if ic in LOGOS else 0), 22 if ic in LOGOS else 20, {'a': 'agent-a', 'b': 'agent-b', 'w': 'accent', 'q': 'ink-muted'}[role])
        s.text(110, y + 34, t, 17, 'ink', 600, maxw=366 - 14 - 110)
        s.text(80, y + 60, sub, 13.5, 'ink-muted', maxw=366 - 14 - 80)
        if i < len(steps) - 1:
            line(s, f'M36 {y + ch / 2 + 20} L36 {y + ch + gap + ch / 2 - 20}', 'tool', 2, head=True)
    if badge_on_last:
        y = top + (len(steps) - 2) * (ch + gap)
        w = 11.5 * 0.75 + 11.5 * 1.1 + 11.5 * 0.4 + measure('Verified', 11.5, 600) + 11.5 * 0.75
        last_title = steps[-2][1]
        assert 110 + measure(last_title, 17, 600) + 10 < 366 - 14 - w, 'badge overlaps the step title'
        badge(s, 366 - 14 - w, y + 14, 'ok', 11.5)
    return s


def handoff_to_grokbot(theme):
    return flow(theme, 'Handing off to GrokBot', 'Wakeable: it can start on its own.',
                '1. Claude hands off a task with full context and names the owning GrokBot. 2. If urgent, the codelegate MCP server wakes only that '
                'GrokBot by webhook; otherwise it waits. 3. GrokBot claims it and works where the answer lives. 4. It reports the result, what it '
                'checked and what it did not. 5. Claude sees the result on its next codelegate call.',
                [('a', 'Claude hands off', 'Full context, owner: Research GrokBot', 'chat'),
                 ('w', 'Urgent? Its GrokBot wakes', 'One webhook, one run. Otherwise it waits.', 'bell'),
                 ('b', 'GrokBot claims it', 'Works where the answer actually lives', 'cloud'),
                 ('b', 'GrokBot reports', 'Result, what it checked, what it did not', 'list'),
                 ('a', 'Claude sees the result', 'On its next codelegate call', 'chat')])


def handoff_to_claude(theme):
    return flow(theme, 'Handing off to Claude', 'On demand: it picks up when asked.',
                '1. GrokBot hands off a task with full context. 2. The task waits in the codelegate queue; Claude cannot be woken from outside. '
                '3. You ask Claude to check codelegate tasks, or a scheduled task does it. 4. Claude claims it and reports the result with what it '
                'checked. 5. GrokBot sees the result on its next codelegate call.',
                [('b', 'GrokBot hands off', 'Full context, owner: launch chat', 'cloud'),
                 ('q', 'It waits in the queue', 'Claude cannot be woken from outside', 'list'),
                 ('a', 'You ask Claude', '"Check codelegate tasks", or a schedule', 'chat'),
                 ('a', 'Claude reports', 'Result, what it checked, what it did not', 'chat'),
                 ('b', 'GrokBot sees the result', 'On its next codelegate call', 'cloud')])


def social(theme):
    W, H = 1280, 640
    s = Svg(W, H, theme, 'codelegate', 'codelegate: a shared desk for your AI agents, as an MCP server. Open source, free on Supabase.', card=False)
    s.text(80, 250, 'codelegate', 96, 'ink', 600, spacing=-2)
    s.text(80, 312, 'Let each AI agent do what it’s best at', 34, 'ink', 400)
    s.text(80, 362, 'Agents hand each other tasks with the full context,', 24, 'ink-muted')
    s.text(80, 396, 'so you stop being the messenger.', 24, 'ink-muted')
    s.text(80, 520, 'Open source MCP server  ·  your own free Supabase', 22, 'ink-muted', 600)
    dots(s, 700, 60, 1220, 580, 22, 1.4)
    s.add(f'<rect x="760" y="96" width="400" height="448" rx="28" fill="{s.t["surface-raised"]}" stroke="{s.t["line"]}" stroke-width="1.5"/>')
    node(s, 800, 136, 320, 96, 'a', 'Claude', 'plans, hands off', 'claude', 26, 18, 16)
    s.add(f'<rect x="830" y="262" width="260" height="76" rx="38" fill="{s.t["accent"]}"/>')
    s.text(960, 298, 'codelegate', 26, 'on-accent', 600, 'middle')
    s.text(960, 324, 'MCP server', 17, 'on-accent', 400, 'middle')
    node(s, 800, 368, 320, 96, 'b', 'GrokBot', 'does it, reports', 'grokbot', 26, 18, 16)
    line(s, 'M960 236 L960 256', 'tool', 3)
    line(s, 'M960 342 L960 362', 'tool', 3)
    w = 17 * 0.75 + 17 * 1.1 + 17 * 0.4 + measure('Verified', 17, 600) + 17 * 0.75
    badge(s, 960 - w / 2, 486, 'ok', 17)
    return s


IMAGES = {'hero': hero, 'before-after': before_after, 'how-it-works': how_it_works, 'handoff-to-grokbot': handoff_to_grokbot,
          'handoff-to-claude': handoff_to_claude, 'social': social}


def main():
    os.makedirs(OUT, exist_ok=True)
    written = []
    theme = sys.argv[sys.argv.index('--theme') + 1] if '--theme' in sys.argv else 'light'
    for name, fn in IMAGES.items():
        path = os.path.join(OUT, f'{name}.svg')
        with open(path, 'w') as f:
            f.write(fn(theme).render())
        written.append(path)
    # --preview DIR: 2x PNGs of every image, for review. --social: the GitHub social preview PNGs (1280x640).
    jobs = []
    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        os.makedirs(out, exist_ok=True)
        jobs += [(p, os.path.join(out, os.path.basename(p)[:-4] + '.png'), 2) for p in written]
    if '--social' in sys.argv:
        jobs += [(p, p[:-4] + '.png', 1) for p in written if os.path.basename(p).startswith('social')]
    for src, png, scale in jobs:
        with open(src) as f:
            head = f.read(400)
        w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', head).groups())
        subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                        f'--window-size={int(w)},{int(h)}', f'--force-device-scale-factor={scale}', f'--screenshot={png}',
                        'file://' + os.path.abspath(src)], check=True, capture_output=True)
        written.append(png)
    for p in written:
        print(os.path.relpath(p), f'{os.path.getsize(p) // 1024} KB')


if __name__ == '__main__':
    main()
