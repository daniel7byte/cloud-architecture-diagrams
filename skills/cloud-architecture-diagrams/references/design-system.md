# Design system

The reference is the AWS Architecture Icons deck (https://aws.amazon.com/architecture/icons/). Other providers reuse
the same grammar with their own colors and icons. All values below are encoded in `scripts/archdiagram.py`;
change them there, never per diagram.

## Canvas and page

- Light mode only. White background, no shadows, no gradients, no rounded "app" cards around services.
- Diagram canvas: 1400–2100 px wide. The page adds a 90 px header (title 21 px, subtitle 12.5 px, optional logo
  and right-aligned tag), optional notes columns (Purpose, Assumptions, Open decisions...) and a one-line mono
  footer with the source and date.
- The HTML viewer fits the whole page to the window and zooms with the wheel; the PNG is rendered at 2x.

## Typography

| Use | Font | Size | Weight | Color |
| --- | --- | --- | --- | --- |
| Group title | IBM Plex Sans | 13 (11.5 for subnets) | 600 | preset title color |
| Service label | IBM Plex Sans | 13 (12 inside cards) | 600 | `#1F2328` |
| Sublabel | IBM Plex Sans | 11.5 (11 inside dense cards) | 400 | `#57606A` |
| Identifiers (CIDR, ARN, account) | IBM Plex Mono | 11 | 400 | `#57606A` |
| Section heading (LEGEND, STACK) | IBM Plex Sans | 11, letter-spacing 0.8 | 700 | `#57606A` |
| Connector label | IBM Plex Sans | 11.5 | 400–600 | connector color, white halo |

Sentence case everywhere except section headings and status tags. Two or three short lines per node at most.

## Containers (`GROUPS` presets)

Stroke 1.5 px, corner radius 2. Dashed = `6 4`. Title at the top-left, preset icon 26 px in the corner.

| kind | stroke | dashed | fill | icon |
| --- | --- | --- | --- | --- |
| `aws-cloud` | `#242F3E` | no | — | AWS Cloud logo |
| `aws-account` | `#E7157B` | no | — | account |
| `region` | `#00A4A6` | yes | — | region flag |
| `az` | `#147EBA` | yes | — | — |
| `vpc` | `#8C4FFF` | no | — | VPC |
| `public-subnet` | `#7AA116` | yes | — | public subnet lock |
| `private-subnet` | `#00A4A6` | yes | — | private subnet lock |
| `security-group` | `#DD344C` | no | — | — |
| `asg` | `#ED7100` | yes | — | auto scaling |
| `datacenter` / `onprem` | `#7D8998` | no | — | corporate data center |
| `gcp` | `#4285F4` | yes | — | Google Cloud logo |
| `gcp-project` | `#5F6368` | no | — | project |
| `gcp-region` / `gcp-zone` | `#5F6368` | yes | — | — |
| `gcp-vpc` | `#1A73E8` | no | — | VPC |
| `gcp-subnet` | `#34A853` | yes | — | — |
| `azure` | `#0078D4` | no | — | Azure logo |
| `azure-subscription` | `#0063B1` | no | — | subscription |
| `azure-resource-group` | `#767676` | yes | — | resource group |
| `azure-region` | `#0078D4` | yes | — | — |
| `azure-vnet` | `#0078D4` | no | `#F5FAFE` | VNet |
| `azure-subnet` | `#0078D4` | yes | — | subnet |
| `services` | `#879596` | no | `#FAFBFC` | — (regional / managed services column) |
| `security` | `#DD344C` | no | `#FFF8F8` | — (security and audit) |
| `external` / `cicd` | `#545B64` | no | — | — |
| `edge` | `#F38020` | no | `#FFFAF5` | — (third-party CDN / edge) |
| `cloud` | `#242F3E` | no | — | — (provider-neutral) |
| `k8s` | `#326CE5` | yes | — | Kubernetes |

A preset icon that has not been downloaded is left out silently, so a diagram never breaks for a group icon. Any
argument passed to `group()` overrides the preset.

## Icons

- Official icons only (see `icons.md`). AWS resource icons come in `_Light` (dark ink, for white backgrounds) and
  `_Dark`; the tools pick `_Light`.
- Sizes: global or main services 40–48, resources 32–40, rows in lists 28–32, chips 14, group corners 20–26.
- Do not recolor service icons. Monochrome brand logos get their official color from Simple Icons.

## Connectors

- Default: `#545B64`, 1.6 px, filled triangle head. Primary user path can use `#1F2328` at 2–2.2 px.
- Dashed `5 4` = not always active (failover, deploy, optional). Explain it in the legend.
- Color only with meaning: green `#1E7A55` replication or source of truth, blue `#1A73E8` failover or deploy,
  amber `#9A6B00` scheduled or degraded, observability `#425CC7`.
- Orthogonal routes only. Arrows stop 5 px before an icon (`Box.left/right/top/bottom` do this).

## States and tags

| Element | Meaning | Style |
| --- | --- | --- |
| `status("ACTIVE", GREEN)` | environment state | solid, white uppercase text |
| `pill("WRITER", "solid")` | role of a stateful node | green solid |
| `pill("READER", "outline", "#147EBA")` | replica | outlined |
| `pill("STANDBY", "ghost", AMBER)` | passive until promoted | dashed outline |
| `instance(state=...)` | card around the node | primary: soft green fill · replica: gray border · standby: dashed amber |
| `chip(on=False)` | workload scaled to zero | dashed, gray text |
| `badge("P")` | classification tag on a card edge | outlined, small |
| `num(n)` | numbered flow, explained in the legend | filled circle, `hollow=True` for secondary flows |

## Legend

Always present when the diagram uses more than the default line. Content: containers used, line styles, states,
numbered flows. Put it in the right column under the external services, or in a left column for wide grids.
