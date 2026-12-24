# archdiagram API

`from archdiagram import Diagram, Box, hv, vh, hvh, vhv, tw` plus the colors `INK`, `MUTED`, `LINE`, `ARROW`,
`WHITE`, `GREEN`, `AMBER`, `RED`, `BLUE`, `PURPLE` and `SOFT[color]` (light fill for each). `GROUPS` holds the
container presets (see design-system.md).

Coordinates are absolute canvas pixels. Text `y` is the baseline. Every shape call returns a `Box`.

## Box

`x, y, w, h, cx, cy, x2, y2`, and `left / right / top / bottom`: edge midpoints pushed 5 px out, so an arrow that
ends there stops just short of the shape. Build any other point from `cx`, `cy`, `x2`, `y2`.

## Diagram(width, height, *, key, title, subtitle, tag, logo, icons, footer, notes, lang, aria)

| Argument | Meaning |
| --- | --- |
| `width, height` | canvas of the diagram; the page adds header, notes and footer around it |
| `key` | short CSS prefix; unique per diagram when several are embedded in one HTML page |
| `title, subtitle, tag` | page header; `tag` is the small text at the right (environment, date) |
| `logo` | path to your own logo for the header (never a vendor's) |
| `icons` | folder or list of folders searched for icons before the bundled `gen-*` ones |
| `notes` | `[(heading, text), ...]` shown as columns under the diagram (Purpose, Assumptions, Open questions) |
| `footer` | one mono line: sources and generation date |

## Containers and nodes

| Call | Notes |
| --- | --- |
| `group(x, y, w, h, kind=None, title="", *, sub=None, icon=None, color=None, dashed=None, fill=None, tcolor=None, isize=26, size=13, halo=False, mono_sub=True)` | `kind` from `GROUPS`; explicit arguments override the preset; `icon=False` hides the preset icon; `sub` = second line (mono by default) |
| `node(icon, cx, cy, label, sub=(), size=40, lcolor, scolor, lsize=13)` | label centered under the icon; `label` may be a list (one line each); `sub` a str or list |
| `row(icon, cx, cy, label, sub=None, size=32, lcolor, scolor, badge=None, bx=None, side="right")` | text beside the icon; `sub` a str or list; `side="left"` puts the text left of the icon (frees the right side for connectors); `icon=None` = text only |
| `card(x, y, w, h, icons, label, subs=(), badges=(), fill, stroke, sw, lcolor, size=32)` | white card, icons on the left, badges on the top edge |
| `instance(x, y, icon, name, role=None, subs=(), state="primary", w=104, color=GREEN)` | stateful node: `state` primary / replica / standby; `role` text of the pill (WRITER, READER, STANDBY) |
| `chip(x, y, label, icon=None, on=True, w=122)` | workload chip; `on=False` dashed and gray (scaled to zero) |

## Connectors

| Call | Notes |
| --- | --- |
| `arrow(pts, color=ARROW, dashed=False, end=True, start=False, sw=1.6, label=None, lx=None, ly=None, anchor="middle", lcolor=None, dash="5 4", lweight=400)` | polyline through `pts`; `start=True` adds a head at the first point (two-way); `end=False` for a plain trunk; label defaults to 6 px above the midpoint of first and last point |
| `line(x1, y1, x2, y2, color=LINE, sw=1, dash=None)` | straight line (buses, separators); counted by lint |
| `hv(a, b)` / `vh(a, b)` | one elbow: horizontal then vertical / vertical then horizontal |
| `hvh(a, b, x)` / `vhv(a, b, y)` | two elbows through the channel at `x` / `y` |

## Text, tags and legend

| Call | Notes |
| --- | --- |
| `text(x, y, s, size=11.5, weight=400, color=MUTED, anchor="start", mono=False, halo=False, ls=0, on_line=False)` | `halo=True` for text placed over lines (lint then allows lines through it) |
| `lines(x, y, rows, dy=15.5, **text_kw)` | several lines; a row can be `(text, {overrides})` |
| `status(x, y, text, color)` · `pill(cx, y, text, style="solid"/"outline"/"ghost", color)` · `badge(x, y, text, fill, ink)` | tags |
| `num(cx, cy, n, color=ARROW, hollow=False)` | numbered flow marker |
| `table(x, y, headers, rows, cols, dy=15, mono=True)` | `cols` = x offset of each column from `x`, e.g. `[0, 120]` |
| `section(x, y, text, w=None)` | small-caps heading (LEGEND, LINES) with an optional rule of width `w` |
| `legend_box(x, y, label, kind)` · `legend_line(x, y, label, color, dashed)` · `legend_num(x, y, n, label)` | legend entries; each returns the x where the next entry can start on the same line |
| `rect` · `circle` · `diamond` · `chevron` · `icon(name, cx, cy, size)` · `image(path_or_name, x, y, w, h)` | primitives |
| `tw(text, size=11.5, bold=False, mono=False)` | estimated text width, for placing tags after titles |

## Output and checks

| Call | Notes |
| --- | --- |
| `save(base, formats=("svg", "html", "png", "drawio"), lint=True)` | writes `<base>.<ext>`; add `"fragment"` for an embeddable SVG without header |
| `lint(tol=1, gap=4)` | list of findings (also printed by `save`) |
| `svg()` · `page_svg()` · `html()` | strings, for embedding elsewhere |
