#!/usr/bin/env python3
"""Translate an archdiagram SVG into an editable draw.io (diagrams.net) file.

    python3 drawio_export.py out.drawio a.svg [b.svg ...]    # one page per SVG
    (Diagram.save() calls convert() for you)

The SVG becomes native draw.io cells, not an embedded picture:

    rect             rectangle; a container when it encloses other shapes (cloud > region > VPC > AZ > subnet)
    circle           ellipse;  polygon with 4 points -> rhombus, 6 points -> step (chevron)
    line / polyline  connector with explicit waypoints, block arrowheads where the SVG has markers
    text             text cell; consecutive lines with the same style become one paragraph
    image            shape=image with the icon embedded as a data URI (icons stay images, everything else editable)
    small rect / circle followed by its text (badges, pills, numbered circles) -> one shape with a label

Texts and shapes inside a rectangle become its children, so moving a group in draw.io moves its content.
Supported SVG subset: exactly what archdiagram.py emits (translate() transforms only).
"""
import html
import re
import sys
import xml.etree.ElementTree as ET

SANS, MONO = "IBM Plex Sans", "IBM Plex Mono"
FONT_SRC = {
    SANS: "https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DIBM%2BPlex%2BSans%3A400%2C600%2C700",
    MONO: "https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DIBM%2BPlex%2BMono%3A400%2C600",
}
INHERIT = ("font-size", "fill", "font-weight", "text-anchor", "letter-spacing", "stroke", "stroke-width", "stroke-dasharray")
EPS = 0.6
DRAWIO_TOP = 4  # vertical offset draw.io adds to HTML labels (measured in the viewer)


# ───────────────────────────── SVG reading ─────────────────────────────
def num(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def color(v):
    if not v or v == "none":
        return "none"
    v = v.upper()
    if re.fullmatch(r"#[0-9A-F]{3}", v):
        v = "#" + "".join(c * 2 for c in v[1:])
    return v


def parse(svg_text):
    root = ET.fromstring(svg_text)
    vb = [num(v) for v in (root.get("viewBox") or "0 0 0 0").replace(",", " ").split()]
    W, H = num(root.get("width"), vb[2]), num(root.get("height"), vb[3])
    recs = []

    def walk(el, ctx, tx, ty):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "style", "marker", "title", "desc"):
            return
        a = dict(ctx)
        for k in INHERIT:
            if k in el.attrib:
                a[k] = el.attrib[k]
        cls = el.get("class", "").split()
        a["mono"] = any(c == "mono" or c.endswith("-mono") for c in cls)
        a["halo"] = any(c.endswith("-halo") for c in cls)
        tr = el.get("transform")
        if tr:
            m = re.fullmatch(r"\s*translate\(\s*([-\d.]+)[\s,]*([-\d.]*)\s*\)\s*", tr)
            if not m:
                raise ValueError(f"unsupported transform: {tr}")
            tx += float(m[1])
            ty += float(m[2] or 0)
        if tag in ("svg", "g"):
            for c in el:
                walk(c, a, tx, ty)
            return
        stroke = dict(stroke=color(a.get("stroke")), sw=num(a.get("stroke-width"), 1.0), dash=a.get("stroke-dasharray"))
        if tag == "image":
            href = el.get("href") or el.get("{http://www.w3.org/1999/xlink}href")
            recs.append(dict(kind="image", x=num(el.get("x")) + tx, y=num(el.get("y")) + ty,
                             w=num(el.get("width")), h=num(el.get("height")), href=href))
        elif tag == "rect":
            x, y = num(el.get("x")) + tx, num(el.get("y")) + ty
            w, h = num(el.get("width")), num(el.get("height"))
            if x == 0 and y == 0 and w == W and h == H:
                return  # page background
            recs.append(dict(kind="rect", x=x, y=y, w=w, h=h, fill=color(a.get("fill")), rx=num(el.get("rx")), **stroke))
        elif tag == "circle":
            cx, cy, r = num(el.get("cx")) + tx, num(el.get("cy")) + ty, num(el.get("r"))
            recs.append(dict(kind="ellipse", x=cx - r, y=cy - r, w=2 * r, h=2 * r, fill=color(a.get("fill")), rx=0, **stroke))
        elif tag == "polygon":
            pts = [tuple(float(v) for v in p.split(",")) for p in el.get("points").split()]
            pts = [(px + tx, py + ty) for px, py in pts]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            x, y, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
            if len(pts) == 4:
                kind, extra = "rhombus", {}
            elif len(pts) == 6:
                kind, extra = "step", {"size": pts[5][0] - x}
            else:
                raise ValueError(f"unsupported polygon with {len(pts)} points")
            recs.append(dict(kind=kind, x=x, y=y, w=w, h=h, fill=color(a.get("fill")), rx=0, **stroke, **extra))
        elif tag in ("line", "polyline"):
            if tag == "line":
                pts = [(num(el.get("x1")), num(el.get("y1"))), (num(el.get("x2")), num(el.get("y2")))]
            else:
                pts = [tuple(float(v) for v in p.split(",")) for p in el.get("points").split()]
            pts = [(px + tx, py + ty) for px, py in pts]
            recs.append(dict(kind="edge", pts=pts, arrow=bool(el.get("marker-end")), arrow_start=bool(el.get("marker-start")),
                             **stroke))
        elif tag == "text":
            txt = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
            if txt:
                recs.append(dict(kind="text", ax=num(el.get("x")) + tx, y=num(el.get("y")) + ty,
                                 fs=num(a.get("font-size"), 16), color=color(a.get("fill", "#000000")),
                                 bold=a.get("font-weight") in ("600", "700", "bold"), mono=a["mono"], halo=a["halo"],
                                 anchor=a.get("text-anchor", "start"), ls=num(a.get("letter-spacing")),
                                 lines=[txt], dy=None))
        else:
            raise ValueError(f"unsupported SVG element: {tag}")

    walk(root, {"mono": False}, 0.0, 0.0)
    return W, H, recs


# ───────────────────────────── text geometry ─────────────────────────────
def char_w(t):
    return t["fs"] * (0.6 if t["mono"] else (0.56 if t["bold"] else 0.53)) + t["ls"]


def text_w(t):
    return max(len(s) for s in t["lines"]) * char_w(t) + 4


def baseline_off(fs, lh):
    """Top of the text box to the first baseline (IBM Plex metrics), minus draw.io's own offset."""
    return lh / 2 + 0.375 * fs + DRAWIO_TOP


def line_h(t):
    return t["dy"] or round(t["fs"] * 1.2, 2)


def text_box(t):
    lh, w = line_h(t), text_w(t)
    x = t["ax"] - {"start": 0, "middle": w / 2, "end": w}[t["anchor"]]
    return x, t["y"] - baseline_off(t["fs"], lh), w, lh * len(t["lines"])


def tstyle_key(t):
    return (t["fs"], t["color"], t["bold"], t["mono"], t["anchor"], t["ls"], t.get("halo", False))


def inside(px, py, r):
    return r["x"] - EPS <= px <= r["x"] + r["w"] + EPS and r["y"] - EPS <= py <= r["y"] + r["h"] + EPS


def anchor_pt(t):
    return t["ax"], t["y"] - t["fs"] * 0.35


# ───────────────────────────── transforms ─────────────────────────────
def merge_labels(recs):
    """Glue text to its shape for badges, pills, numbered circles and polygons."""
    out, i = [], 0
    while i < len(recs):
        r = recs[i]
        out.append(r)
        i += 1
        if r["kind"] not in ("rect", "ellipse", "rhombus", "step"):
            continue
        small = r["kind"] == "ellipse" or (r["kind"] == "rect" and r["h"] <= 26)
        if not small and r["kind"] == "rect":
            continue
        group = []
        while i < len(recs) and recs[i]["kind"] == "text" and inside(*anchor_pt(recs[i]), r):
            if group and (tstyle_key(recs[i]) != tstyle_key(group[0]) or small):
                break
            group.append(recs[i])
            i += 1
        if group:
            t0 = dict(group[0])
            t0["lines"] = [g["lines"][0] for g in group]
            if len(group) > 1:
                t0["dy"] = group[1]["y"] - group[0]["y"]
            if r["kind"] == "ellipse":
                t0["anchor"], t0["ax"] = "middle", r["x"] + r["w"] / 2
            r["label"] = t0
    return out


def merge_paragraphs(recs):
    """Consecutive lines (same x, same style, constant leading) -> one paragraph."""
    out = []
    for r in recs:
        p = out[-1] if out else None
        if (r["kind"] == "text" and p and p["kind"] == "text" and tstyle_key(r) == tstyle_key(p)
                and abs(r["ax"] - p["ax"]) < 0.01):
            dy = r["y"] - (p["y"] + (len(p["lines"]) - 1) * (p["dy"] or 0))
            if (p["dy"] is None and r["fs"] <= dy <= r["fs"] * 2.2) or (p["dy"] is not None and abs(dy - p["dy"]) < 0.01):
                p["dy"] = dy
                p["lines"].append(r["lines"][0])
                continue
        out.append(dict(r) if r["kind"] == "text" else r)
    return out


def bbox(r):
    if r["kind"] == "edge":
        xs, ys = [p[0] for p in r["pts"]], [p[1] for p in r["pts"]]
        return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    if r["kind"] == "text":
        return text_box(r)
    return r["x"], r["y"], r["w"], r["h"]


def assign_parents(recs):
    """Parent = smallest rectangle drawn earlier that contains the shape."""
    for i, r in enumerate(recs):
        if r["kind"] == "text":
            last = dict(r, y=r["y"] + (len(r["lines"]) - 1) * (r["dy"] or 0))
            pts = [anchor_pt(r), anchor_pt(last)]
        elif r["kind"] == "edge":
            pts = r["pts"]
        else:
            x, y, w, h = bbox(r)
            pts = [(x, y), (x + w, y + h)]
        best = None
        for j in range(i):
            c = recs[j]
            if c["kind"] != "rect" or c.get("label") or c["h"] <= 26:
                continue
            if all(inside(px, py, c) for px, py in pts) and (best is None or c["w"] * c["h"] < best["w"] * best["h"]):
                best = c
        r["parent"] = best
        if best is not None:
            best["has_children"] = True


# ───────────────────────────── mxGraph output ─────────────────────────────
def fmt(v):
    v = round(v, 2)
    return str(int(v)) if v == int(v) else str(v)


def stroke_style(r):
    s = f"strokeColor={r['stroke']};"
    if r["stroke"] != "none":
        s += f"strokeWidth={fmt(r['sw'])};"
        if r["dash"]:
            s += f"dashed=1;dashPattern={' '.join(fmt(num(v)) for v in r['dash'].replace(',', ' ').split())};fixDash=1;"
    return s


def font_style(t):
    fam = MONO if t["mono"] else SANS
    s = (f"fontFamily={fam};fontSource={FONT_SRC[fam]};fontSize={fmt(t['fs'])};"
         f"fontColor={t['color']};fontStyle={1 if t['bold'] else 0};")
    if t.get("halo"):
        s += "labelBackgroundColor=#FFFFFF;"
    return s


def image_style(href):
    """draw.io stores embedded images as `image=data:<mime>,<base64>`: the `;base64` is dropped because
    `;` separates style keys; the editor adds it back when drawing."""
    m = re.fullmatch(r"data:([\w/+.-]+);base64,(.+)", href, re.S)
    if not m:
        raise ValueError("only base64 data URI images are supported")
    return ("shape=image;html=1;imageAspect=0;aspect=fixed;verticalLabelPosition=bottom;verticalAlign=top;"
            f"strokeColor=none;fillColor=none;image=data:{m[1]},{m[2]};")


def label_html(t):
    body = "<br>".join(html.escape(s, quote=False) for s in t["lines"])
    css = []
    if t["ls"]:
        css.append(f"letter-spacing:{fmt(t['ls'])}px")
    if len(t["lines"]) > 1:
        css.append(f"line-height:{fmt(t['dy'])}px")
    return f'<div style="{";".join(css)}">{body}</div>' if css else body


def attr(v):
    return html.escape(str(v), quote=True)


class Page:
    def __init__(self, name, W, H):
        self.name, self.W, self.H, self.cells, self.n = name, W, H, [], 0

    def nid(self):
        self.n += 1
        return f"c{self.n}"

    def vertex(self, style, x, y, w, h, value="", parent="1"):
        cid = self.nid()
        self.cells.append(f'<mxCell id="{cid}" value="{attr(value)}" style="{attr(style)}" vertex="1" parent="{parent}">'
                          f'<mxGeometry x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" as="geometry"/></mxCell>')
        return cid

    def edge(self, style, pts, parent="1"):
        cid = self.nid()
        (sx, sy), (ex, ey), mid = pts[0], pts[-1], pts[1:-1]
        way = ('<Array as="points">' + "".join(f'<mxPoint x="{fmt(x)}" y="{fmt(y)}"/>' for x, y in mid) + "</Array>") if mid else ""
        self.cells.append(f'<mxCell id="{cid}" value="" style="{attr(style)}" edge="1" parent="{parent}">'
                          f'<mxGeometry relative="1" as="geometry"><mxPoint x="{fmt(sx)}" y="{fmt(sy)}" as="sourcePoint"/>'
                          f'<mxPoint x="{fmt(ex)}" y="{fmt(ey)}" as="targetPoint"/>{way}</mxGeometry></mxCell>')
        return cid

    def xml(self, did):
        return (f'<diagram id="{did}" name="{attr(self.name)}"><mxGraphModel dx="{fmt(self.W)}" dy="{fmt(self.H)}" grid="0" '
                f'gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
                f'pageWidth="{fmt(self.W)}" pageHeight="{fmt(self.H)}" background="#FFFFFF" math="0" shadow="0"><root>'
                f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def build(svg_text, name):
    W, H, recs = parse(svg_text)
    recs = merge_paragraphs(merge_labels(recs))
    assign_parents(recs)
    pg = Page(name, W, H)
    for r in recs:
        par = r["parent"]
        ox, oy = (par["x"], par["y"]) if par else (0, 0)
        pid = par["id"] if par else "1"
        k = r["kind"]
        if k == "edge":
            size = fmt(max(5, 6 * r["sw"]))
            st = ("edgeStyle=none;html=1;rounded=0;"
                  + (f"startArrow=block;startFill=1;startSize={size};" if r.get("arrow_start") else "startArrow=none;")
                  + (f"endArrow=block;endFill=1;endSize={size};" if r["arrow"] else "endArrow=none;")
                  + stroke_style(r))
            r["id"] = pg.edge(st, [(x - ox, y - oy) for x, y in r["pts"]], pid)
        elif k == "image":
            r["id"] = pg.vertex(image_style(r["href"]), r["x"] - ox, r["y"] - oy, r["w"], r["h"], "", pid)
        elif k == "text":
            x, y, w, h = text_box(r)
            st = ("text;html=1;whiteSpace=nowrap;overflow=visible;strokeColor=none;fillColor=none;spacing=0;verticalAlign=top;"
                  f"align={ {'start': 'left', 'middle': 'center', 'end': 'right'}[r['anchor']] };" + font_style(r))
            r["id"] = pg.vertex(st, x - ox, y - oy, w, h, label_html(r), pid)
        else:
            shape = {"rect": "rounded={};".format(1 if r["rx"] else 0)
                             + (f"absoluteArcSize=1;arcSize={fmt(2 * r['rx'])};" if r["rx"] else ""),
                     "ellipse": "ellipse;", "rhombus": "rhombus;",
                     "step": f"shape=step;perimeter=stepPerimeter;fixedSize=1;size={fmt(r.get('size', 0))};"}[k]
            st = shape + f"html=1;whiteSpace=nowrap;fillColor={r['fill']};" + stroke_style(r)
            if r.get("has_children"):
                st += "container=1;collapsible=0;recursiveResize=0;"
            value, t = "", r.get("label")
            if t:
                value = label_html(t)
                top = t["y"] - baseline_off(t["fs"], line_h(t)) - r["y"]
                st += f"verticalAlign=top;spacing=0;spacingTop={fmt(top)};" + font_style(t)
                if t["anchor"] == "middle":
                    off = t["ax"] - (r["x"] + r["w"] / 2)
                    st += "align=center;" + (f"spacingLeft={fmt(2 * off)};" if off > 0.3 else
                                             f"spacingRight={fmt(-2 * off)};" if off < -0.3 else "")
                elif t["anchor"] == "start":
                    st += f"align=left;spacingLeft={fmt(t['ax'] - r['x'])};"
                else:
                    st += f"align=right;spacingRight={fmt(r['x'] + r['w'] - t['ax'])};"
            r["id"] = pg.vertex(st, r["x"] - ox, r["y"] - oy, r["w"], r["h"], value, pid)
    return pg


def convert(pages):
    """pages = [(svg_text, page_name), ...] -> .drawio XML text (one page each)."""
    built = [build(s, n) for s, n in pages]
    body = "".join(p.xml(f"p{i + 1}") for i, p in enumerate(built))
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<mxfile host="archdiagram" agent="cloud-architecture-diagrams/drawio_export.py" version="24.0.0" '
           f'pages="{len(built)}">{body}</mxfile>\n')
    ET.fromstring(out.split("\n", 1)[1])  # well-formed check
    return out


if __name__ == "__main__":
    import pathlib
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    dst, srcs = pathlib.Path(sys.argv[1]), [pathlib.Path(p) for p in sys.argv[2:]]
    dst.write_text(convert([(p.read_text(encoding="utf-8"), p.stem) for p in srcs]), encoding="utf-8")
    print(f"{dst}  {len(srcs)} page(s)")
