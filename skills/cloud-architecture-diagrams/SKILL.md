---
name: cloud-architecture-diagrams
description: Draws professional cloud architecture diagrams as code in the AWS Architecture Icons visual style, for AWS, Google Cloud, Azure or multicloud systems, with official service icons and brand logos downloaded on demand. Produces one Python script that renders a standalone SVG, a zoomable HTML page, a 2x PNG and an editable draw.io file. Use it when someone asks for an architecture diagram, cloud or infrastructure diagram, deployment or network diagram (VPC, subnets, availability zones), a .drawio file, or to document or update the architecture of a repository.
license: MIT (see LICENSE.txt)
compatibility: Python 3.9+ (standard library only). Chrome, Chromium or Edge for the PNG. Network access to download icons.
metadata:
  author: daniel7byte
  version: "1.0.0"
---

# Cloud architecture diagrams

One Python script per diagram describes every box, icon and arrow with absolute coordinates. Running it writes:

| File | Use |
| --- | --- |
| `<name>.svg` | standalone page: header, diagram, notes, footer |
| `<name>.html` | self-contained viewer (wheel or + / − to zoom, drag to pan, double click to reset) |
| `<name>.png` | 2x raster for docs, slides and chat |
| `<name>.drawio` | editable in diagrams.net: native containers, connectors and text, icons embedded |

The look follows the AWS Architecture Icons guidelines: light mode, thin colored containers (cloud › region › VPC ›
AZ › subnet), official 32–48 px icons, orthogonal arrows, IBM Plex type. Google Cloud and Azure get their own
container presets and official icons in the same visual language, so one diagram can mix providers.

Scripts need only the Python standard library. Run every command from the root of the user's project.
`$SKILL` below stands for this skill's folder as installed: usually `.claude/skills/cloud-architecture-diagrams`
(project install), `~/.claude/skills/cloud-architecture-diagrams` (user install) or `.agents/skills/...`.
Diagram files go in `docs/architecture/` unless the project already keeps its docs elsewhere.

## Workflow

### 1. Survey the real system. Never invent nodes

Everything drawn must come from evidence. Read, in this order, whatever exists:

| Source | What to extract |
| --- | --- |
| IaC: `*.tf`, `cdk*/`, `sst.config.ts`, `Pulumi.*`, `template.yaml`, `serverless.yml`, `*.bicep`, Helm charts, k8s manifests, `docker-compose.yml` | compute, data stores, queues, networks, regions, accounts |
| CI/CD: `.github/workflows/*`, `.gitlab-ci.yml`, `azure-pipelines.yml`, `cloudbuild.yaml` | branches → environments, deploy steps, OIDC roles, registries |
| README and docs | accounts, things managed outside IaC, domains and registrars |
| Application code | external services: grep for SDKs and hosts (`stripe`, `googleapis`, `graph.microsoft`, `bedrock`, `openai`...) |

Confirm each node with a grep before drawing it. Resources that are commented out are not drawn. If there is no
code (the user describes the system), write the list back and get it confirmed. Commands per stack:
[references/survey.md](references/survey.md).

Before touching coordinates, write a plain list of nodes, groups and edges (with labels). That list is the spec.

### 2. Get the icons

Use `$SKILL/scripts/icons.py` (official sources only, cached, every file logged in `SOURCES.md`):

```bash
I=docs/architecture/icons
python3 $SKILL/scripts/icons.py preset aws-groups,aws-core --dir $I     # ~75 common AWS icons with short names
python3 $SKILL/scripts/icons.py preset gcp-core,azure-core,cloud-logos,devops-brands --dir $I
python3 $SKILL/scripts/icons.py search "rds proxy"                       # all providers; prints ids for `add`
python3 $SKILL/scripts/icons.py add aws res:Amazon-RDS-Proxy-Instance --as aws-rds-proxy --dir $I
python3 $SKILL/scripts/icons.py add brand pusher --dir $I                # Simple Icons, official color
python3 $SKILL/scripts/icons.py add iconify logos:google-gmail --as brand-gmail --dir $I
python3 $SKILL/scripts/icons.py list --dir $I                            # the names you can draw with
```

Presets are the quick start; step 5 deletes whatever the diagram ended up not using.

Never draw a vendor's logo by hand. If no official icon exists, use a bundled generic pictogram (`gen-api`,
`gen-worker`, `gen-bank`... in `assets/icons/`) with the product name as the label. Details:
[references/icons.md](references/icons.md).

### 3. Write the generator

Copy `$SKILL/assets/template.py` to `docs/architecture/diagram.py` and edit it. It finds the skill's scripts on
its own (project or user install, or `$ARCHDIAGRAM_SCRIPTS`). Generated files are never edited by hand: change
the script and run it again. Two complete scripts to learn from: `assets/examples/aws-web-app.py` (VPC with three
AZs, CI/CD timeline, numbered flows) and `assets/examples/multicloud.py` (AWS, Google Cloud and Azure side by
side). Read them before composing anything bigger than the template.

```python
from archdiagram import Diagram, hv, vh
d = Diagram(1600, 900, title="Payments platform", subtitle="AWS us-east-1 · production", icons="docs/architecture/icons",
            notes=[("Purpose", "..."), ("Assumptions", "...")], footer="Source: infra/*.tf · generated 2026-12-24")
d.group(280, 20, 1000, 860, "aws-cloud", "AWS Cloud · prod account")
api = d.row("aws-lambda", 400, 300, "API", "Node 22 · 1 GB")
db = d.instance(520, 420, "aws-aurora-postgresql", "Aurora PG", "WRITER", ["PITR 35 days"])
d.arrow([api.bottom, (api.cx, 390), (db.cx, 390), db.top], label="SQL")   # row() labels sit right of the icon
d.save("docs/architecture/payments")          # .svg .html .png .drawio
```

API summary (all coordinates are absolute; every drawing call returns a `Box` with `left/right/top/bottom` anchor
points 5 px outside the shape, ready for arrows, plus `cx/cy/x2/y2`). Every parameter:
[references/api.md](references/api.md).

| Call | Draws |
| --- | --- |
| `group(x, y, w, h, kind, title, sub=, icon=, fill=, dashed=)` | container; `kind` picks official colors and icon (`aws-cloud`, `region`, `az`, `vpc`, `public-subnet`, `private-subnet`, `gcp`, `gcp-vpc`, `azure`, `azure-vnet`, `services`, `security`, `external`, `edge`, `cicd`, ...) |
| `node(icon, cx, cy, label, sub, size)` | icon with label centered below; for rows of services; `label` and `sub` take lists |
| `row(icon, cx, cy, label, sub, size, side=)` | icon with text on its right (`side="left"`: on its left); for columns, lists, pipelines and hubs |
| `card(x, y, w, h, icons, label, subs, badges)` | white card with icons on the left |
| `instance(x, y, icon, name, role, subs, state)` | stateful node with role pill: `primary` / `replica` / `standby` |
| `chip(x, y, label, icon, on)` | workload chip (pods, tasks); `on=False` = scaled to zero |
| `arrow(points, label=, lx=, ly=, anchor=, color=, dashed=, start=, end=)` | orthogonal connector; label gets a white halo; `start=True` = two-way |
| `num(cx, cy, n)` · `status(x, y, text, color)` · `pill(...)` · `badge(...)` | flow markers and tags |
| `text` · `lines` · `rect` · `line` · `icon` · `table` · `section` | primitives |
| `legend_box` · `legend_line` · `legend_num` | legend entries (return the next x) |
| `hv(a, b)` · `vh(a, b)` · `hvh(a, b, x)` · `vhv(a, b, y)` | elbow routes through a free channel |

### 4. Run, lint, look

```bash
python3 docs/architecture/diagram.py
```

`save()` runs `lint()` first and prints every collision it estimates: text over text, text within 4 px of an icon,
a connector crossing a label or an icon, text touching a container border, anything outside the canvas. Fix all
of them; labels that belong on a line use `halo=True` (arrow labels do this already). Widths are estimates, so
then open the PNG once and go through the checklist below. Iterate until lint is clean and the checklist passes.

### 5. Deliver

Drop the icons no diagram uses (list every page SVG that shares the folder; without `--yes` it only lists):

```bash
python3 $SKILL/scripts/icons.py prune docs/architecture/architecture.svg --dir docs/architecture/icons --yes
python3 $SKILL/scripts/drawio_preview.py docs/architecture/architecture.drawio   # what diagrams.net will show
```

Report the four paths. Keep the script, the `icons/` folder and its `SOURCES.md` in the repository so the
diagram can be regenerated when the infrastructure changes. Put what the evidence could not settle (a missing
integration, a resource with no visible consumer) in the `notes` as open questions instead of guessing an edge.

## Visual system

Full specification: [references/design-system.md](references/design-system.md). The essentials:

- Light mode, white background, IBM Plex Sans for text and IBM Plex Mono for identifiers (CIDRs, ARNs, queue
  names, account IDs).
- Container colors come from the presets: AWS Cloud `#242F3E`, Region `#00A4A6` dashed, AZ `#147EBA` dashed,
  VPC `#8C4FFF`, public subnet `#7AA116` dashed, private subnet `#00A4A6` dashed, security `#DD344C` with
  `#FFF8F8` fill. Do not invent colors for containers.
- Icon sizes by role: main services 40–48 px, resources 32–40, rows inside lists 28–32, chips 14.
- Labels 13 px semibold, sublabels 11.5 px gray, at most 2–3 short lines. Long names go on two label lines.
- Connectors `#545B64` 1.6 px. Color a connector only when the color means something and the legend says what.
- Every diagram carries a legend for the containers, line styles and states it uses, plus numbered flows when
  four or more paths matter.

## Layout rules that prevent collisions

Full patterns with coordinates: [references/layout.md](references/layout.md).

1. Three columns: actors and CI/CD on the left (vertical timeline), the cloud in the middle, external services
   and the legend on the right. Inside the region, put regional services left of the VPC so egress flows right.
   Serverless without a VPC: one horizontal lane per flow inside the region (pattern E in layout.md).
2. Lanes: inside repeated columns (AZs, clouds), stack entry → compute → data on one vertical lane and put labels
   on the side away from the lane. The lane never crosses a title.
3. Keep group titles short (`AZ us-east-1a`, `App subnet`) and keep every vertical connector to the right of the
   title text of the containers it enters.
4. Leave free channels 10–20 px wide between columns and route long connectors through them.
5. Fan-out through one bus: one line to a vertical or horizontal bus, then short arrows to each target. Same for
   workers: one group, one arrow in, one arrow out.
6. `node()` labels sit under the icon, so never connect `node()`s vertically. Use `row()` in vertical columns.
   A hub reached from several sides (a table, a bus) uses `row(side="left")` or `row()` and takes its connectors
   on the free sides; plan them before placing it.
7. Arrow labels: horizontal runs above the line (default); vertical runs to the right with `anchor="start"`.
8. Put a label crossing a border in the free corner of the receiving container instead.
9. An edge to a whole container (deploys to a region, VPN to a VPC) ends 5 px outside its border.

## Review checklist

- [ ] Every node and edge is backed by the survey; nothing commented-out or imagined is drawn.
- [ ] `lint` prints nothing.
- [ ] No label touches a line, a border or another label in the PNG; sublabels clear the title of the group below.
- [ ] Every icon loads (an empty square means a wrong name; `IconNotFound` lists where it looked).
- [ ] Each container color and line style used appears in the legend.
- [ ] The page reads at 100% zoom on a laptop screen; nothing important hides at the edges.
- [ ] `drawio_preview.py` shows the same diagram, with movable containers (see [references/drawio.md](references/drawio.md)).
- [ ] Footer says where the data came from and the generation date.

## Files

| Path | Content |
| --- | --- |
| `scripts/archdiagram.py` | drawing engine, presets, lint, SVG/HTML/PNG output |
| `scripts/drawio_export.py` | SVG → draw.io converter (also a CLI that merges several SVGs into one multi-page file) |
| `scripts/drawio_preview.py` | renders a `.drawio` with the official diagrams.net viewer to PNG |
| `scripts/icons.py` | icon search, download, presets, prune and `SOURCES.md` |
| `assets/template.py` | starting script with the three-column skeleton |
| `assets/examples/` | two complete diagrams to read and copy from |
| `assets/icons/` | generic pictograms (`gen-*`), MIT |
| `references/` | API, design system, layout patterns, icons, draw.io, survey commands |
