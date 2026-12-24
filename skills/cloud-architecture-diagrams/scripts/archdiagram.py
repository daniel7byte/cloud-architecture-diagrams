#!/usr/bin/env python3
"""archdiagram: cloud architecture diagrams drawn as code, in the AWS Architecture Icons visual language.

Works for AWS, Google Cloud, Azure and multicloud: every provider gets its own container presets (GROUPS)
and official icons; the look (light mode, thin colored containers, 32-48 px icons, orthogonal arrows) is shared.

One Python script describes the diagram with absolute coordinates; `Diagram.save()` writes it as

    <name>.svg      standalone page (header + diagram + notes), fixed size, fonts via Google Fonts
    <name>.html     self-contained viewer: wheel / + / - to zoom, drag to pan, double click or 0 to reset
    <name>.png      2x raster via headless Chrome / Chromium / Edge (skipped with a warning if none is found)
    <name>.drawio   editable diagrams.net file: native shapes, connectors and text; icons as embedded images

Icons are SVG files referenced by name without extension (`aws-lambda`, `gcp-cloud-run`, `azure-aks`,
`group-vpc`, `brand-github`).
They are looked up in the directories given to `Diagram(icons=...)`, then in the skill's bundled
`assets/icons` (generic pictograms `gen-*`). Fetch vendor icons with `scripts/icons.py`.

Requires only the Python 3.9+ standard library.
"""
import base64
import html
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap

HERE = pathlib.Path(__file__).resolve().parent
BUNDLED_ICONS = HERE.parent / "assets" / "icons"
sys.path.insert(0, str(HERE))

# ───────────────────────────── palette ─────────────────────────────
INK = "#1F2328"        # labels
MUTED = "#57606A"      # sublabels
LINE = "#D0D7DE"       # hairlines, card borders
ARROW = "#545B64"      # default connector
WHITE = "#FFFFFF"
GREEN, AMBER, RED, BLUE, PURPLE = "#1E7A55", "#9A6B00", "#B42318", "#1A73E8", "#7B4FD6"
SOFT = {GREEN: "#F0F8F4", AMBER: "#FFF8E6", RED: "#FFF6F5", BLUE: "#F3F8FF", PURPLE: "#F4F0FC"}

# Container presets. kind: (stroke, dashed, icon or None, fill, title color)
# AWS kinds follow the official AWS group colors; GCP and Azure kinds follow each vendor's diagram conventions
# expressed in the same visual language. A preset icon that is not downloaded is simply left out.
GROUPS = {
    # neutral
    "cloud":          ("#242F3E", False, None, "none", "#242F3E"),           # any provider, no logo
    "security":       ("#DD344C", False, None, "#FFF8F8", "#C02A40"),        # cross-cutting security / audit
    "services":       ("#879596", False, None, "#FAFBFC", "#545B64"),        # regional / managed services column
    "external":       ("#545B64", False, None, "none", "#1F2328"),           # third-party systems
    "edge":           ("#F38020", False, None, "#FFFAF5", "#B85C00"),        # CDN / edge provider (third party)
    "cicd":           ("#545B64", False, None, "none", "#1F2328"),
    "onprem":         ("#7D8998", False, "group-corporate-data-center", "none", "#545B64"),
    "k8s":            ("#326CE5", True, "brand-kubernetes", "none", "#326CE5"),
    # AWS
    "aws-cloud":      ("#242F3E", False, "group-aws-cloud", "none", "#242F3E"),
    "aws-account":    ("#E7157B", False, "group-aws-account", "none", "#C7106A"),
    "region":         ("#00A4A6", True, "group-region", "none", "#00797B"),
    "az":             ("#147EBA", True, None, "none", "#147EBA"),
    "vpc":            ("#8C4FFF", False, "group-vpc", "none", "#7A3FEB"),
    "public-subnet":  ("#7AA116", True, "group-public-subnet", "none", "#5B7A0C"),
    "private-subnet": ("#00A4A6", True, "group-private-subnet", "none", "#00797B"),
    "security-group": ("#DD344C", False, None, "none", "#C02A40"),
    "asg":            ("#ED7100", True, "group-auto-scaling", "none", "#B85600"),
    "datacenter":     ("#7D8998", False, "group-corporate-data-center", "none", "#545B64"),
    "ec2-contents":   ("#ED7100", False, "group-ec2-instance-contents", "none", "#B85600"),
    # Google Cloud
    "gcp":            ("#4285F4", True, "logo-google-cloud", "none", "#1A73E8"),
    "gcp-project":    ("#5F6368", False, "gcp-project", "none", "#3C4043"),
    "gcp-region":     ("#5F6368", True, None, "none", "#5F6368"),
    "gcp-zone":       ("#5F6368", True, None, "none", "#5F6368"),
    "gcp-vpc":        ("#1A73E8", False, "gcp-vpc", "none", "#1A73E8"),
    "gcp-subnet":     ("#34A853", True, None, "none", "#188038"),
    # Azure
    "azure":          ("#0078D4", False, "logo-azure", "none", "#0063B1"),
    "azure-subscription": ("#0063B1", False, "azure-subscription", "none", "#0063B1"),
    "azure-resource-group": ("#767676", True, "azure-resource-group", "none", "#505050"),
    "azure-region":   ("#0078D4", True, None, "none", "#0063B1"),
    "azure-vnet":     ("#0078D4", False, "azure-vnet", "#F5FAFE", "#0063B1"),
    "azure-subnet":   ("#0078D4", True, "azure-subnet", "none", "#0063B1"),
}

SANS = '"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif'
MONO = '"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace'
FONTS_URL = ("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600"
             "&family=IBM+Plex+Sans:wght@400;600;700&display=swap")

E = lambda s: html.escape(str(s), quote=False)


def tw(s, size=11.5, bold=False, mono=False):
    """Approximate rendered width of a string in IBM Plex (good to ±5%)."""
    return len(str(s)) * size * (0.6 if mono else 0.58 if bold else 0.54)


# ───────────────────────────── routing helpers ─────────────────────────────
def hv(a, b):
    """Horizontal, then vertical."""
    return [a, (b[0], a[1]), b]


def vh(a, b):
    """Vertical, then horizontal."""
    return [a, (a[0], b[1]), b]


def hvh(a, b, x):
    """Horizontal to channel x, vertical, horizontal into b."""
    return [a, (x, a[1]), (x, b[1]), b]


def vhv(a, b, y):
    """Vertical to channel y, horizontal, vertical into b."""
    return [a, (a[0], y), (b[0], y), b]


class Box:
    """Bounds of something drawn. `left/right/top/bottom` are edge midpoints pushed out by `gap`
    so arrows stop just short of the icon."""
    gap = 5

    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    cx = property(lambda s: s.x + s.w / 2)
    cy = property(lambda s: s.y + s.h / 2)
    x2 = property(lambda s: s.x + s.w)
    y2 = property(lambda s: s.y + s.h)
    left = property(lambda s: (s.x - s.gap, s.cy))
    right = property(lambda s: (s.x2 + s.gap, s.cy))
    top = property(lambda s: (s.cx, s.y - s.gap))
    bottom = property(lambda s: (s.cx, s.y2 + s.gap))

    def __repr__(self):
        return f"Box(x={self.x:g}, y={self.y:g}, w={self.w:g}, h={self.h:g})"


class IconNotFound(FileNotFoundError):
    pass


# ───────────────────────────── diagram ─────────────────────────────
class Diagram:
    def __init__(self, width, height, *, key="ad", title="", subtitle="", tag="", logo=None, icons=(),
                 aria=None, footer="", notes=(), lang="en"):
        """
        width, height  canvas of the diagram itself (the page adds header and footer around it)
        key            short CSS prefix, unique per diagram when several are embedded in one page
        title/subtitle header text of the standalone page; tag = small text at the header's right
        logo           optional path to a PNG/SVG shown at the header's left (your logo, not a vendor's)
        icons          directories searched for icons, in order, before the bundled ones
        footer         one-line footer (mono); notes = [(heading, text), ...] columns under the diagram
        """
        self.W, self.H, self.k = width, height, key
        self.title, self.subtitle, self.tag, self.logo = title, subtitle, tag, logo
        self.footer, self.notes, self.lang = footer, list(notes), lang
        self.aria = aria or title or "Architecture diagram"
        self.icon_dirs = [pathlib.Path(p) for p in ([icons] if isinstance(icons, (str, os.PathLike)) else icons)]
        self.icon_dirs.append(BUNDLED_ICONS)
        self.o = []
        self.items = []     # (kind, x, y, w, h, text) for lint()
        self.segs = []      # polylines (arrows and lines) for lint()
        self.borders = []   # group rectangles for lint()
        self._uri = {}
        self.halo_width = 4

    # ── icons
    def find_icon(self, name):
        for d in self.icon_dirs:
            for ext in ("", ".svg", ".png"):
                p = d / f"{name}{ext}"
                if p.is_file():
                    return p
        dirs = ", ".join(str(d) for d in self.icon_dirs)
        raise IconNotFound(f"icon '{name}' not found in: {dirs}\n"
                           f"  fetch it:  python3 {HERE / 'icons.py'} search <query>   then   icons.py add ... "
                           f"--dir {self.icon_dirs[0]}")

    def uri(self, name):
        if name not in self._uri:
            self._uri[name] = icon_data_uri(self.find_icon(name))
        return self._uri[name]

    def add(self, s):
        self.o.append(s)

    def _track(self, kind, x, y, w, h, text=""):
        self.items.append((kind, x, y, w, h, text))

    # ── primitives
    def text(self, x, y, s, size=11.5, weight=400, color=MUTED, anchor="start", mono=False, halo=False, ls=0,
             on_line=False):
        """Single line. (x, y) is the baseline anchor. halo=True paints a white outline so the text
        stays legible on top of connectors."""
        cls = " ".join(c for c, on in ((f"{self.k}-mono", mono), (f"{self.k}-halo", halo)) if on)
        a = f' class="{cls}"' if cls else ""
        a += f' font-weight="{weight}"' if weight != 400 else ""
        a += f' text-anchor="{anchor}"' if anchor != "start" else ""
        a += f' letter-spacing="{ls}"' if ls else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}"{a}>{E(s)}</text>')
        w = tw(s, size, weight >= 600, mono) + ls * len(str(s))
        x0 = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
        self._track("label" if (halo or on_line) else "text", x0, y - 0.76 * size, w, 1.04 * size, str(s))

    def lines(self, x, y, rows, dy=15.5, **kw):
        """Several lines; a row may be (text, {overrides})."""
        for i, r in enumerate(rows):
            if isinstance(r, tuple):
                self.text(x, y + i * dy, r[0], **{**kw, **r[1]})
            else:
                self.text(x, y + i * dy, r, **kw)

    def rect(self, x, y, w, h, fill="none", stroke=LINE, sw=1, dash=None, rx=0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        r = f' rx="{rx:g}"' if rx else ""
        st = f' stroke="{stroke}" stroke-width="{sw:g}"' if stroke != "none" else ' stroke="none"'
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{r} fill="{fill}"{st}{d}/>')
        return Box(x, y, w, h)

    def line(self, x1, y1, x2, y2, color=LINE, sw=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" stroke-width="{sw:g}"{d}/>')
        self.segs.append([(x1, y1), (x2, y2)])

    def circle(self, cx, cy, r, fill=WHITE, stroke=ARROW, sw=1.5):
        st = f' stroke="{stroke}" stroke-width="{sw:g}"' if stroke != "none" else ' stroke="none"'
        self.add(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{fill}"{st}/>')

    def diamond(self, cx, cy, w, h, fill=SOFT[AMBER], stroke="#B7791F", sw=1.4):
        self.add(f'<polygon points="{cx - w / 2:g},{cy:g} {cx:g},{cy - h / 2:g} {cx + w / 2:g},{cy:g} {cx:g},{cy + h / 2:g}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}"/>')
        return Box(cx - w / 2, cy - h / 2, w, h)

    def chevron(self, x, y, w, h, fill=ARROW, notch=12):
        """Step shape for timelines / pipelines (left notch, right point)."""
        cy = y + h / 2
        self.add(f'<polygon points="{x:g},{y:g} {x + w - notch:g},{y:g} {x + w:g},{cy:g} {x + w - notch:g},{y + h:g} '
                 f'{x:g},{y + h:g} {x + notch:g},{cy:g}" fill="{fill}"/>')
        return Box(x, y, w, h)

    def icon(self, name, cx, cy, size=40):
        """Icon centered on (cx, cy). Returns its Box."""
        self.add(f'<image href="{self.uri(name)}" x="{cx - size / 2:g}" y="{cy - size / 2:g}" '
                 f'width="{size:g}" height="{size:g}"/>')
        self._track("icon", cx - size / 2, cy - size / 2, size, size, name)
        return Box(cx - size / 2, cy - size / 2, size, size)

    def image(self, path_or_name, x, y, w, h):
        """Arbitrary image (e.g. your own logo). Accepts an icon name or a file path."""
        p = pathlib.Path(path_or_name)
        if p.is_file():
            mime = "image/png" if p.suffix.lower() == ".png" else "image/svg+xml"
            href = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
        else:
            href = self.uri(str(path_or_name))
        self.add(f'<image href="{href}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"/>')

    def _marker(self, color):
        return f"{self.k}-ah-{color[1:].lower()}"

    def arrow(self, pts, color=ARROW, dashed=False, end=True, start=False, sw=1.6, label=None, lx=None, ly=None,
              anchor="middle", lcolor=None, dash="5 4", lweight=400):
        """Orthogonal polyline with arrowheads. Labels get a white halo. Without lx/ly the label goes
        6 px above the midpoint between the first and last point (good for straight horizontal runs);
        for vertical runs pass lx to the right of the line and anchor='start'."""
        d = " ".join(f"{x:g},{y:g}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dashed else ""
        me = f' marker-end="url(#{self._marker(color)})"' if end else ""
        ms = f' marker-start="url(#{self._marker(color)})"' if start else ""
        self.add(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{sw:g}"{da}{me}{ms}/>')
        self.segs.append(list(pts))
        if label:
            if lx is None:
                (x1, y1), (x2, y2) = pts[0], pts[-1]
                lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 6
            self.text(lx, ly, label, color=lcolor or color, anchor=anchor, halo=True, weight=lweight)

    # ── composites
    def group(self, x, y, w, h, kind=None, title="", *, color=None, icon=None, dashed=None, fill=None, sub=None,
              tcolor=None, isize=26, size=13, halo=False, mono_sub=True):
        """Container with title (and official group icon in the top-left corner).
        kind = one of GROUPS (aws-cloud, region, az, vpc, public-subnet, private-subnet, ...);
        any explicit argument overrides the preset. icon=False suppresses the preset icon."""
        pc, pd, pi, pf, pt = GROUPS.get(kind, (ARROW, False, None, "none", INK))
        color = color or pc
        dashed = pd if dashed is None else dashed
        icon = pi if icon is None else (icon or None)
        fill = pf if fill is None else fill
        tcolor = tcolor or pt
        if icon:
            try:
                self.find_icon(icon)
            except IconNotFound:
                if icon == pi:       # preset icon not downloaded: draw the group without it
                    icon = None
                else:
                    raise
        b = self.rect(x, y, w, h, fill=fill, stroke=color, sw=1.5, dash="6 4" if dashed else None, rx=2)
        self.borders.append((x, y, w, h, title))
        tx = x + 9
        if icon:
            self.icon(icon, x + 1 + isize / 2, y + 1 + isize / 2, isize)
            tx = x + isize + 8
        if title:
            self.text(tx, y + 18, title, size=size, weight=600, color=tcolor, halo=halo)
        if sub:
            self.text(tx, y + 33, sub, size=11, mono=mono_sub)
        return b

    def node(self, name, cx, cy, label, sub=(), size=40, lcolor=INK, scolor=MUTED, lsize=13):
        """Icon with label (and sublabels) centered below. Use in rows, never in vertical columns
        joined by connectors (the labels collide with the lines): use row() there."""
        b = self.icon(name, cx, cy, size)
        y = cy + size / 2 + 16
        labels = label if isinstance(label, (list, tuple)) else [label]
        for i, l in enumerate(labels):
            self.text(cx, y + i * 16, l, size=lsize, weight=600, color=lcolor, anchor="middle")
        y += 16 * (len(labels) - 1)
        subs = [sub] if isinstance(sub, str) else sub
        for i, s in enumerate(subs):
            self.text(cx, y + 16 + i * 15, s, color=scolor, anchor="middle")
        return b

    def row(self, name, cx, cy, label, sub=None, size=32, lcolor=INK, scolor=MUTED, badge=None, bx=None,
            side="right"):
        """Icon with the label (+ sublabel lines, a str or a list) beside it. The workhorse for service lists
        and vertical pipelines. side="left" puts the text left of the icon (anchored at its end), which
        frees the right side for connectors: use it for hubs reached from several directions."""
        b = self.icon(name, cx, cy, size) if name else Box(cx - size / 2, cy - size / 2, size, size)
        left = side == "left"
        x = cx - size / 2 - 10 if left else cx + size / 2 + 10
        anchor = "end" if left else "start"
        if sub:
            self.text(x, cy - 2, label, size=13, weight=600, color=lcolor, anchor=anchor)
            subs = [sub] if isinstance(sub, str) else list(sub)
            self.lines(x, cy + 14, subs, dy=14.5, color=scolor, anchor=anchor)
        else:
            self.text(x, cy + 4.5, label, size=13, weight=600, color=lcolor, anchor=anchor)
        if badge:
            self.badge(bx, cy - 8.5, badge)
        return b

    def card(self, x, y, w, h, icons, label, subs=(), badges=(), fill=WHITE, stroke=LINE, sw=1, lcolor=INK, size=32):
        """White card with one or more icons on the left and text on the right; badges sit on the top edge."""
        b = self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=4)
        n = len(icons)
        for i, ic in enumerate(icons):
            self.icon(ic, x + 12 + size / 2 + i * (size + 6), y + h / 2, size)
        tx = x + 12 + n * (size + 6) + 4 if n else x + 12
        block = 16 + 15.5 * len(subs)
        ty = y + h / 2 - block / 2 + 11.5
        self.text(tx, ty, label, size=13, weight=600, color=lcolor)
        for i, s in enumerate(subs):
            if isinstance(s, tuple):
                self.text(tx, ty + 16 + i * 15.5, s[0], **s[1])
            else:
                self.text(tx, ty + 16 + i * 15.5, s)
        bx = x + w - 8
        for k in reversed(badges):
            bw = tw(k, 11.5, True) + 12
            bx -= bw
            self.badge(bx, y - 8.5, k)
            bx -= 4
        return b

    def instance(self, x, y, icon, name, role=None, subs=(), state="primary", w=104, color=GREEN):
        """Stateful instance card (database, cache, broker node) with a role pill.
        state: primary (soft green fill, solid pill: WRITER / PRIMARY) · replica (white, outline pill: READER)
               · standby (dashed amber border, ghost pill: STANDBY)."""
        h = 92 + 14 * len(subs) if role else 70 + 14 * len(subs)
        if state == "primary":
            b = self.rect(x, y, w, h, fill=SOFT.get(color, WHITE), stroke=color, sw=1.4, rx=4)
        elif state == "replica":
            b = self.rect(x, y, w, h, fill=WHITE, stroke="#9FB3C8", sw=1.2, rx=4)
        else:
            b = self.rect(x, y, w, h, fill=WHITE, stroke=AMBER, sw=1.2, dash="4 3", rx=4)
        self.icon(icon, x + w / 2, y + 24, 32)
        ink = color if state == "primary" else INK
        self.text(x + w / 2, y + 56, name, size=12, weight=600, color=ink, anchor="middle")
        ty = y + 74
        if role:
            style, pc = {"primary": ("solid", color), "replica": ("outline", "#147EBA"), "standby": ("ghost", AMBER)}[state]
            self.pill(x + w / 2, y + 63, role, style, pc)
            ty = y + 96
        self.lines(x + w / 2, ty, list(subs), dy=14, size=11, color=color if state == "primary" else MUTED, anchor="middle")
        return b

    def badge(self, x, y, s, fill=None, ink=None):
        """Small outlined tag (x, y = top-left). Default colors cycle by text for P/R/DA-style classes."""
        preset = {"P": (SOFT[GREEN], GREEN), "R": ("#FFF4D6", AMBER), "DA": ("#FDECEA", RED)}
        f, k = preset.get(s, ("#F6F8FA", MUTED))
        fill, ink = fill or f, ink or k
        w = tw(s, 11.5, True) + 12
        self.rect(x, y, w, 17, fill=fill, stroke=ink, sw=1, rx=3)
        self.text(x + w / 2, y + 12.6, s, size=11.5, weight=700, color=ink, anchor="middle")
        return w

    def status(self, x, y, s, color=GREEN):
        """Solid uppercase status label (ACTIVE / STANDBY). x, y = top-left. Returns its width."""
        w = tw(s, 11.5, True) + 18
        self.rect(x, y, w, 19, fill=color, stroke="none", rx=3)
        self.text(x + w / 2, y + 13.6, s, size=11.5, weight=700, color=WHITE, anchor="middle", ls=0.4)
        return w

    def pill(self, cx, y, s, style="solid", color=GREEN):
        """Rounded role tag centered on cx (WRITER / READER / REPLICA). style: solid | outline | ghost."""
        w = tw(s, 10.5, True) + 14
        fill, stroke, ink, dash = {"solid": (color, "none", WHITE, None), "outline": (WHITE, color, color, None),
                                   "ghost": (WHITE, color, color, "3 2")}[style]
        self.rect(cx - w / 2, y, w, 17, fill=fill, stroke=stroke, sw=1.2, dash=dash, rx=8.5)
        self.text(cx, y + 12.5, s, size=10.5, weight=700, color=ink, anchor="middle", ls=0.3)
        return w

    def num(self, cx, cy, n, color=ARROW, hollow=False):
        """Numbered circle for flows explained in the legend."""
        self.circle(cx, cy, 10.5, fill=WHITE if hollow else color, stroke=color if hollow else "none", sw=1.6)
        self.text(cx, cy + 4.2, str(n), size=11.5, weight=700, color=color if hollow else WHITE, anchor="middle",
                  on_line=True)

    def chip(self, x, y, label, icon=None, on=True, w=122):
        """Compact workload chip (pods, functions) inside a subnet. on=False = scaled to zero / disabled."""
        self.rect(x, y, w, 22, fill="#EEF3FD" if on else WHITE, stroke="#9DB5E8" if on else "#A7B0BA", sw=1,
                  dash=None if on else "3 2", rx=3)
        tx = x + 8
        if icon:
            self.icon(icon, x + 11, y + 11, 14)
            tx = x + 22
        self.text(tx, y + 15, label, size=11, color=INK if on else MUTED)
        return Box(x, y, w, 22)

    def table(self, x, y, headers, rows, cols, dy=15, mono=True):
        """Small table: headers bold, rows in mono. cols = x offsets of each column."""
        for h, cx in zip(headers, cols):
            self.text(x + cx, y, h, size=11, weight=700, color=MUTED, ls=0.4)
        self.line(x, y + 5, x + cols[-1] + max(tw(r[-1], 11, mono=mono) for r in rows), y + 5, color=LINE)
        for i, r in enumerate(rows):
            for v, cx in zip(r, cols):
                self.text(x + cx, y + 18 + i * dy, v, size=11, color=INK, mono=mono)

    def section(self, x, y, s, w=None):
        """Small caps heading with an optional rule (STACK, LEGEND...)."""
        self.text(x, y, s.upper(), size=11, weight=700, color=MUTED, ls=0.8)
        if w:
            self.line(x, y + 8, x + w, y + 8, color=LINE)

    # ── legend pieces (each returns the x where the next item can start)
    def legend_box(self, x, y, label, kind=None, *, stroke=None, fill="none", dashed=None, w=18):
        pc, pd, _, pf, _ = GROUPS.get(kind, (ARROW, False, None, "none", INK))
        stroke = stroke or pc
        dashed = pd if dashed is None else dashed
        fill = pf if (fill == "none" and kind) else fill
        self.rect(x, y - 11, w, 13, fill=fill, stroke=stroke, sw=1.5, dash="4 3" if dashed else None, rx=2)
        self.text(x + w + 7, y, label, color=INK)
        return x + w + 7 + tw(label) + 22

    def legend_line(self, x, y, label, color=ARROW, dashed=False):
        self.line(x, y - 4, x + 30, y - 4, color=color, sw=1.8, dash="5 4" if dashed else None)
        self.text(x + 37, y, label, color=INK)
        return x + 37 + tw(label) + 22

    def legend_num(self, x, y, n, label, color=ARROW, hollow=False):
        self.num(x + 10, y - 4, n, color, hollow)
        self.text(x + 27, y, label, color=INK)
        return x + 27 + tw(label) + 22

    # ── output
    def svg(self, xmlns=True):
        """Diagram fragment (no header). Styles and marker ids are prefixed with `key`, so several
        fragments can live in one HTML page."""
        body = "".join(self.o)
        colors = sorted(set(re.findall(rf'url\(#{self.k}-ah-([0-9a-f]{{6}})\)', body)))
        markers = "".join(
            f'<marker id="{self.k}-ah-{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#{c}"/></marker>' for c in colors)
        style = (f"<style>.{self.k} text{{font-family:{SANS}}}.{self.k} .{self.k}-mono{{font-family:{MONO}}}"
                 f".{self.k} .{self.k}-halo{{paint-order:stroke;stroke:#FFFFFF;stroke-width:{self.halo_width}px;"
                 f"stroke-linejoin:round}}</style>")
        ns = ' xmlns="http://www.w3.org/2000/svg"' if xmlns else ""
        return (f'<svg{ns} viewBox="0 0 {self.W:g} {self.H:g}" class="{self.k}" role="img" '
                f'aria-label="{html.escape(self.aria)}">{style}<defs>{markers}</defs>{body}</svg>')

    def page_svg(self, pad=28):
        """Standalone page: header (logo, title, subtitle, tag) + diagram + notes columns + footer."""
        frag = self.svg()
        inner = frag[frag.index(">") + 1: frag.rfind("</svg>")]
        has_head = bool(self.title or self.subtitle or self.logo or self.tag)
        head = 90 if has_head else pad
        W = self.W + 2 * pad
        p = Diagram(W, 10, key=self.k, icons=self.icon_dirs[:-1])
        if has_head:
            tx = pad
            if self.logo:
                lp = pathlib.Path(self.logo)
                lw, lh = _image_size(lp)
                h = 28
                w = h * lw / lh if lh else h
                p.image(lp, pad, 22, w, h)
                p.line(pad + w + 16, 16, pad + w + 16, 56, color=LINE)
                tx = pad + w + 32
            p.text(tx, 37 if self.subtitle else 46, self.title, size=21, weight=600, color=INK)
            if self.subtitle:
                p.text(tx, 58, self.subtitle, size=12.5)
            if self.tag:
                p.text(W - pad, 46, self.tag, size=13, weight=600, color=INK, anchor="end")
            p.line(pad, 74, W - pad, 74, color=LINE)
        y0 = head + self.H + 18
        if self.notes:
            p.line(pad, y0, W - pad, y0, color=LINE)
            gap, cols = 28, len(self.notes)
            colw = (W - 2 * pad - (cols - 1) * gap) / cols
            chars = max(20, int(colw / 6.35))
            wrapped = [(k, sum((textwrap.wrap(t, chars) or [""] for t in v.split("\n")), [])) for k, v in self.notes]
            for i, (k, v) in enumerate(wrapped):
                x = pad + i * (colw + gap)
                p.text(x, y0 + 26, k.upper(), size=11.5, weight=700, color=MUTED, ls=0.8)
                p.lines(x, y0 + 47, v, dy=17, size=12.5, color=INK)
            y0 += 47 + max(len(v) for _, v in wrapped) * 17 + 6
        if self.footer:
            p.line(pad, y0, W - pad, y0, color=LINE)
            y0 += 24
            p.text(pad, y0, self.footer, size=11.5, mono=True)
        H = y0 + 18
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:g} {H:g}" width="{W:g}" height="{H:g}" '
                f'class="{self.k}" role="img" aria-label="{html.escape(self.aria)}">'
                f'<style>@import url("{html.escape(FONTS_URL)}");</style>'
                f'<rect width="{W:g}" height="{H:g}" fill="#FFFFFF"/>{"".join(p.o)}'
                f'<g transform="translate({pad},{head})">{inner}</g></svg>'), W, H

    def html(self, page_svg=None):
        page_svg = page_svg or self.page_svg()[0]
        fluid = re.sub(r' width="[\d.]+" height="[\d.]+"', "", page_svg, count=1)
        return VIEWER.format(lang=self.lang, title=E(self.title or self.aria), fonts=html.escape(FONTS_URL), svg=fluid)

    def save(self, base, formats=("svg", "html", "png", "drawio"), lint=True, quiet=False):
        """Write <base>.svg/.html/.png/.drawio (and <base>.fragment.svg with 'fragment').
        Returns the list of written paths. Runs lint() first and prints its findings."""
        base = pathlib.Path(base)
        base.parent.mkdir(parents=True, exist_ok=True)
        if lint:
            issues = self.lint()
            for m in issues:
                print("lint:", m, file=sys.stderr)
        page, PW, PH = self.page_svg()
        out = []
        if "svg" in formats:
            out.append(_write(base.with_suffix(".svg"), page))
        if "fragment" in formats:
            out.append(_write(base.with_name(base.name + ".fragment.svg"), self.svg()))
        if "html" in formats:
            out.append(_write(base.with_suffix(".html"), self.html(page)))
        if "drawio" in formats:
            import drawio_export
            out.append(_write(base.with_suffix(".drawio"), drawio_export.convert([(page, self.title or base.name)])))
        if "png" in formats:
            png = render_png(page, PW, PH, base.with_suffix(".png"))
            if png:
                out.append(png)
        if not quiet:
            for p in out:
                print(f"{p}  {p.stat().st_size // 1024} KB")
            print(f"canvas {self.W:g}x{self.H:g} · page {PW:g}x{PH:g}")
        return out

    # ── quality checks
    def lint(self, tol=1.0, gap=4.0):
        """Approximate collision check: text vs text, text closer than `gap` px to an icon, icon vs icon,
        connectors crossing text or icons (halo labels are allowed on lines), text touching a group border,
        and anything outside the canvas. Widths are estimated, so treat findings as places to look at
        in the PNG."""
        issues = []
        items = self.items
        for kind, x, y, w, h, t in items:
            if x < -tol or y < -tol or x + w > self.W + tol or y + h > self.H + tol:
                issues.append(f"{kind} '{t}' at ({x:.0f},{y:.0f}) {w:.0f}x{h:.0f} goes outside the {self.W:g}x{self.H:g} canvas")
        for i in range(len(items)):
            k1, x1, y1, w1, h1, t1 = items[i]
            for j in range(i + 1, len(items)):
                k2, x2, y2, w2, h2, t2 = items[j]
                ox = min(x1 + w1, x2 + w2) - max(x1, x2)
                oy = min(y1 + h1, y2 + h2) - max(y1, y2)
                g = gap if {k1, k2} in ({"icon", "text"}, {"icon", "label"}) else 0
                if ox > tol - g and oy > tol - g:
                    if k1 == k2 == "icon" and (w1 <= 16 or w2 <= 16):
                        continue
                    how = "overlaps" if ox > tol and oy > tol else f"is closer than {gap:g} px to"
                    issues.append(f"{k1} '{t1}' {how} {k2} '{t2}' near ({max(x1, x2):.0f},{max(y1, y2):.0f})")
        seen = set()
        for pts in self.segs:
            for a, b in zip(pts, pts[1:]):
                for kind, x, y, w, h, t in items:
                    if kind == "label" or (kind == "icon" and w <= 16):
                        continue
                    m = 3 if kind == "icon" else 0   # icons: arrows stop 5 px short, so only real crossings count
                    if _seg_hits(a, b, x + m, y + m, x + w - m, y + h - m) and (kind, t, a, b) not in seen:
                        seen.add((kind, t, a, b))
                        issues.append(f"line ({a[0]:g},{a[1]:g})->({b[0]:g},{b[1]:g}) crosses {kind} '{t}'")
        for bx, by, bw, bh, bt in self.borders:
            edges = (((bx, by), (bx + bw, by)), ((bx, by + bh), (bx + bw, by + bh)),
                     ((bx, by), (bx, by + bh)), ((bx + bw, by), (bx + bw, by + bh)))
            for kind, x, y, w, h, t in items:
                if kind not in ("text", "label"):
                    continue
                m = 2      # a text closer than 2 px to the border also counts
                if any(_seg_hits(a, b, x - m, y - m, x + w + m, y + h + m) for a, b in edges):
                    issues.append(f"{kind} '{t}' touches the border of group '{bt}' near ({x:.0f},{y:.0f})")
        return issues


def icon_data_uri(path):
    """Data URI of an icon file as embedded in the diagrams (SVG cleaned of prolog, comments and title)."""
    p = pathlib.Path(path)
    if p.suffix.lower() == ".png":
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    svg = p.read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.S)
    svg = re.sub(r"<title>.*?</title>\s*", "", svg, flags=re.S)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _seg_hits(a, b, x0, y0, x1, y1):
    """Liang-Barsky: does segment a-b pass through the rectangle?"""
    if x1 <= x0 or y1 <= y0:
        return False
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
    return True


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def _image_size(p):
    if p.suffix.lower() == ".png":
        b = p.read_bytes()
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    s = p.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', s)
    return (float(m[1]), float(m[2])) if m else (1, 1)


# ───────────────────────────── PNG ─────────────────────────────
def find_chrome():
    cands = [os.environ.get("CHROME_PATH"),
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    cands += [shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                                        "chrome", "msedge", "microsoft-edge")]
    return next((c for c in cands if c and os.path.exists(c)), None)


def render_png(page_svg, W, H, out, scale=2):
    """Rasterize with headless Chrome so fonts, halos and markers look exactly like the browser."""
    chrome = find_chrome()
    if not chrome:
        print("png: skipped (no Chrome/Chromium/Edge found; set CHROME_PATH)", file=sys.stderr)
        return None
    tmp = pathlib.Path(tempfile.mkdtemp())
    pg = tmp / "page.html"
    pg.write_text(f'<!doctype html><html><head><meta charset="utf-8"><link href="{html.escape(FONTS_URL)}" rel="stylesheet">'
                  f'<style>html,body{{margin:0;background:#fff}}svg{{display:block;width:{W:g}px;height:{H:g}px}}</style>'
                  f'</head><body>{page_svg}</body></html>', encoding="utf-8")
    out = pathlib.Path(out).resolve()
    cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={scale}",
           "--virtual-time-budget=5000", f"--screenshot={out}", f"--window-size={int(W + .5)},{int(H + .5)}",
           f"--user-data-dir={tmp / 'profile'}", pg.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode != 0 or not out.exists():
        print("png: Chrome failed:", r.stderr[-400:], file=sys.stderr)
        return None
    return out


VIEWER = '''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="{fonts}">
<style>
  html, body {{ margin: 0; height: 100%; background: #FFFFFF; overflow: hidden; }}
  body > svg {{ display: block; width: 100vw; height: 100vh; cursor: grab; touch-action: none; }}
  body > svg.drag {{ cursor: grabbing; }}
  .hint {{ position: fixed; right: 12px; bottom: 8px; font: 11px "IBM Plex Sans", Arial, sans-serif; color: #57606A;
          background: rgba(255,255,255,.9); padding: 2px 6px; border-radius: 3px; }}
  @media print {{ html, body {{ overflow: visible; height: auto; }} body > svg {{ height: auto; }} .hint {{ display: none; }} }}
</style>
</head>
<body>
{svg}
<div class="hint">wheel or + / − to zoom · drag to pan · double click or 0 to reset</div>
<script>
(() => {{
  const svg = document.querySelector('body > svg'), b = svg.viewBox.baseVal, orig = [b.x, b.y, b.width, b.height];
  let vb = orig.slice(), drag = null;
  const set = () => svg.setAttribute('viewBox', vb.join(' '));
  const pt = e => {{ const r = svg.getBoundingClientRect(), s = Math.max(vb[2] / r.width, vb[3] / r.height);
    return [vb[0] + (e.clientX - r.left - (r.width - vb[2] / s) / 2) * s, vb[1] + (e.clientY - r.top - (r.height - vb[3] / s) / 2) * s]; }};
  const zoom = (k, c) => {{ const w = Math.min(orig[2], Math.max(orig[2] / 12, vb[2] * k)), f = w / vb[2];
    vb = [c[0] - (c[0] - vb[0]) * f, c[1] - (c[1] - vb[1]) * f, w, vb[3] * f]; set(); }};
  svg.addEventListener('wheel', e => {{ e.preventDefault(); zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, pt(e)); }}, {{ passive: false }});
  svg.addEventListener('pointerdown', e => {{ drag = [e.clientX, e.clientY]; svg.classList.add('drag'); svg.setPointerCapture(e.pointerId); }});
  svg.addEventListener('pointermove', e => {{ if (!drag) return; const r = svg.getBoundingClientRect(), s = Math.max(vb[2] / r.width, vb[3] / r.height);
    vb[0] -= (e.clientX - drag[0]) * s; vb[1] -= (e.clientY - drag[1]) * s; drag = [e.clientX, e.clientY]; set(); }});
  svg.addEventListener('pointerup', () => {{ drag = null; svg.classList.remove('drag'); }});
  svg.addEventListener('dblclick', () => {{ vb = orig.slice(); set(); }});
  addEventListener('keydown', e => {{ const r = svg.getBoundingClientRect(), mid = pt({{clientX: r.left + r.width / 2, clientY: r.top + r.height / 2}});
    if (e.key === '+' || e.key === '=') zoom(1 / 1.25, mid); else if (e.key === '-') zoom(1.25, mid);
    else if (e.key === '0') {{ vb = orig.slice(); set(); }} }});
}})();
</script>
</body>
</html>
'''
