# cloud-architecture-diagrams

[![skills.sh](https://skills.sh/b/daniel7byte/cloud-architecture-diagrams)](https://skills.sh/daniel7byte/cloud-architecture-diagrams)

An [Agent Skill](https://agentskills.io/) that draws cloud architecture diagrams as code in the AWS Architecture Icons
visual style, for **AWS, Google Cloud, Azure and multicloud** systems. One Python script per diagram renders four
files: a standalone **SVG**, a zoomable **HTML** page, a 2x **PNG** and an editable **draw.io** file.

[Español](README.es.md)

![Web application on AWS across three Availability Zones](examples/aws-web-app/output/aws-web-app.png)

## What it does

- **Reads the real system first.** The agent surveys IaC (Terraform, CDK, SST, Pulumi, CloudFormation, Bicep,
  Helm), CI workflows and application code, and only draws what it can point to in a file.
- **Official icons, downloaded on demand.** `icons.py` finds and fetches icons from the AWS, Google Cloud and
  Azure icon packages, Simple Icons (with the official brand color) and Iconify, caches the packages and logs
  every file in `SOURCES.md`.
- **A consistent visual system.** Light mode, official container colors (cloud › region › VPC › AZ › subnet),
  32–48 px icons, orthogonal connectors with haloed labels, IBM Plex type, legend and numbered flows.
- **A layout linter.** Before writing, it reports text over text, text over icons, connectors crossing labels and
  anything outside the canvas, so the agent fixes collisions before you see them.
- **Editable draw.io output.** Containers, connectors and text become native diagrams.net shapes (moving a VPC
  moves its subnets); icons stay embedded images.

## Install

```bash
npx skills add daniel7byte/cloud-architecture-diagrams
```

Claude Code plugin marketplace:

```text
/plugin marketplace add daniel7byte/cloud-architecture-diagrams
/plugin install cloud-architecture-diagrams@cloud-architecture-diagrams
```

Manual: copy `skills/cloud-architecture-diagrams/` into `~/.claude/skills/` (or `.claude/skills/` in a project, or
your agent's skills folder).

Requirements: Python 3.9+ (standard library only), Chrome, Chromium or Edge for the PNG, and network access the
first time icons are downloaded.

## Use

Ask your agent things like:

- "Draw the cloud architecture of this repository."
- "Make a deployment diagram of our VPC with the three availability zones, as PNG and draw.io."
- "Update docs/architecture after the move from ECS to EKS."
- "Diagram our DR setup: AWS primary, Google Cloud standby."

The agent writes a script such as `docs/architecture/diagram.py`, downloads the icons it needs into
`docs/architecture/icons/`, runs it, fixes what the linter reports and checks the PNG.

You can also use the scripts directly:

```bash
S=.claude/skills/cloud-architecture-diagrams/scripts     # or ~/.claude/skills/... for a user install
python3 $S/icons.py preset aws-groups,aws-core --dir docs/architecture/icons
python3 $S/icons.py search "api gateway"
python3 $S/icons.py add gcp cloud_run --dir docs/architecture/icons
python3 $S/icons.py add brand stripe --dir docs/architecture/icons
python3 $S/icons.py prune docs/architecture/orders.svg --dir docs/architecture/icons --yes   # drop unused icons
python3 $S/drawio_preview.py docs/architecture/orders.drawio                                # check the draw.io
```

```python
import sys; sys.path.insert(0, "/path/to/skills/cloud-architecture-diagrams/scripts")
from archdiagram import Diagram

d = Diagram(900, 420, title="Orders API", icons="docs/architecture/icons")
d.group(20, 20, 860, 380, "aws-cloud", "AWS Cloud · prod")
d.group(40, 60, 820, 320, "region", "us-east-1")
api = d.row("aws-api-gateway", 120, 200, "API Gateway", "REST · /orders")
fn = d.row("aws-lambda", 420, 200, "Lambda", "Node 22 · 512 MB")
db = d.row("aws-dynamodb", 700, 200, "DynamoDB", "orders table")
d.arrow([(260, 200), fn.left])
d.arrow([(540, 200), db.left])
d.save("docs/architecture/orders")   # orders.svg / .html / .png / .drawio
```

## Examples

| | |
| --- | --- |
| [`aws-web-app`](skills/cloud-architecture-diagrams/assets/examples/aws-web-app.py) | CloudFront + WAF → ALB → ECS on Fargate → Aurora and ElastiCache across three AZs, CI/CD timeline, numbered flows |
| [`multicloud`](skills/cloud-architecture-diagrams/assets/examples/multicloud.py) | the same app on AWS (active), Google Cloud (warm standby) and Azure (cold standby) behind Cloudflare, GitOps band |

![One application on three clouds](examples/multicloud/output/multicloud.png)

The scripts live inside the skill (`assets/examples/`), so every install has them as models. Their four outputs
are in `examples/<name>/output/`. Regenerate from a clone with
`python3 skills/cloud-architecture-diagrams/assets/examples/<name>.py` (icons in `examples/icons/`).

## Repository layout

```text
skills/cloud-architecture-diagrams/
  SKILL.md                 instructions the agent follows
  scripts/archdiagram.py   drawing engine, container presets, linter, SVG / HTML / PNG
  scripts/drawio_export.py SVG → draw.io (also merges several diagrams into one multi-page file)
  scripts/drawio_preview.py renders a .drawio with the official diagrams.net viewer
  scripts/icons.py         icon search, download, presets, prune, SOURCES.md
  assets/template.py       starting script (finds the installed skill on its own)
  assets/examples/         two complete diagram scripts
  assets/icons/            generic pictograms (gen-*), MIT
  references/              API, design system, layout patterns, icons, draw.io, survey commands
examples/                  outputs of the two examples and the icons they use
```

## Trademarks

AWS, Google Cloud, Azure and every product logo are trademarks of their owners. The skill uses them only to refer to
each technology in architecture diagrams and never bundles a vendor icon set: it downloads the icons from their
official sources when you need them. `examples/icons/` holds the icons those examples use, with their origin in
`SOURCES.md`.

## License

[MIT](LICENSE)
