# draw.io output

`Diagram.save()` writes `<name>.drawio` by translating the page SVG into native diagrams.net cells
(`scripts/drawio_export.py`). The result opens in diagrams.net (web or desktop), the VS Code extension and
Confluence/Jira apps, and keeps the look of the PNG.

## What becomes what

| SVG | draw.io |
| --- | --- |
| `rect` | rectangle; a **container** when it encloses other shapes, so cloud › region › VPC › AZ › subnet move together |
| small `rect` / `circle` followed by its text | one shape with a label (badges, pills, numbered circles, status tags) |
| `circle` | ellipse |
| `polygon` with 4 / 6 points | rhombus / step (from `diamond()` and `chevron()`) |
| `line`, `polyline` | connector with explicit waypoints; block arrowheads where the SVG has markers |
| `text` | text cell; consecutive lines with the same style merge into one paragraph; halo labels get a white label background |
| `image` | `shape=image` with the icon embedded as a data URI |

Fonts are IBM Plex Sans and Mono loaded from Google Fonts (`fontSource`), so the text metrics match the SVG.

## Limits

- Only what `archdiagram.py` emits is supported: `translate()` transforms, polygons with 4 or 6 points. Hand-written
  SVG with paths, gradients or rotations raises `ValueError`.
- Connectors are positioned with absolute points and are not glued to shapes. Moving a box does not drag its
  arrows; regenerate from the script for structural changes and use draw.io for final touches.
- Icons are images; they can be moved and resized, not restyled.

## Several diagrams in one file

```bash
python3 scripts/drawio_export.py docs/architecture/all.drawio docs/architecture/context.svg docs/architecture/deployment.svg
```

Each SVG becomes a page named after the file. Use the standalone `.svg` written by `save()` (the page with header).

## Checking the result without draw.io installed

Render it with the official viewer in a headless browser: an HTML page with
`<div class="mxgraph" data-mxgraph='{"xml": "<escaped file content>"}'>` and
`<script src="https://viewer.diagrams.net/js/viewer-static.min.js">`, then a Chrome `--screenshot`.
