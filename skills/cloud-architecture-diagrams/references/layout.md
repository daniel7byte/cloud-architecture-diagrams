# Layout patterns

Coordinates are absolute. Decide the grid first (as constants at the top of the script), then place content. The
two scripts in `assets/examples/` (`aws-web-app.py` for patterns A and B, `multicloud.py` for pattern C) lint
clean; read them and copy their structure.

## Pattern A · single cloud, three columns (the default)

```
x:  0 ──── 250   280 ─────────────────────────────── 1450   1480 ──── 1810
    Users         AWS Cloud (account)                        External services
    CI/CD         ├ edge row: Route 53 · CloudFront · WAF    (one vertical bus,
    (vertical     ├ Region                                    short arrows out)
     timeline,    │  ├ Regional services │ VPC (3 AZ lanes)   Legend
     text right)  │  ├ Security & audit  │ IGW at the VPC edge
```

- Edge services that are global (Route 53, CloudFront, WAF, Shield, Global Accelerator) go inside the cloud box
  and above the region.
- Regional services sit left of the VPC; external services right of everything. Egress (NAT → IGW → internet)
  then flows left to right without crossing anything.
- A pink `security` group collects IAM, KMS, CloudTrail, GuardDuty, CloudWatch.
- The CI/CD column is a vertical timeline: icon at x≈30, text at x≈56, connectors between icons with the label
  to the right of the connector. Close it with a small table (branch → environment) and an optional stack row.
- Canvas around 1800 × 930 for three AZs.

## Pattern B · availability zones as lanes

Inside the VPC, each AZ is a column with the same three subnets (public, app, data). Within each column:

- One vertical lane at a fixed offset (`lane = subnet_x + 160` for a 232 px AZ): ALB node → service → cache. The
  label of every icon on the lane sits to its left (`anchor="end"`), so the lane is free.
- Content that does not belong on the lane (task chips, database card) stays left of it.
- Keep titles short so they end before the lane: `AZ us-east-1a`, `Public subnet`, `App subnet`, `Data subnet`.
  Put CIDRs in the notes or in a sublabel when space is tight.
- Feed the lanes from one horizontal bus between the VPC title and the AZ tops.

## Pattern C · multicloud columns

Every cloud gets the same column geometry (provider › region › network | managed services), so the eye compares
them side by side. The global edge spans the top and drops one arrow per cloud. Cross-cloud flows (replication,
backups) are horizontal lines at the height of the data tier; their labels go in the free corner of the receiving
network. GitOps or CI spans the bottom as a horizontal pipeline. See `assets/examples/multicloud.py`.

## Pattern D · hybrid or on-premises

`onprem` group on the left (data center, users, legacy systems), the cloud in the middle, the link between them
(Direct Connect, VPN, Interconnect, ExpressRoute) as icons on the boundary with the tunnel details as a sublabel.

## Pattern E · serverless, no VPC

Functions, queues and managed stores with no network boxes. Keep Pattern A's three columns and, inside the region,
give each flow its own horizontal lane that reads left to right:

```
lane 1  API:     API Gateway ──▶ Lambda api ─────────────┐
lane 2  async:   S3 uploads ──▶ SQS ──▶ Lambda worker ──▶ DynamoDB  (the shared store sits at the right end,
lane 3  batch:   Scheduler ───────────▶ Lambda exporter ─┘           reached from above, left and below)
```

- Lanes 110–130 px apart; `node()` labels under the icons fit between them.
- Entry points (CloudFront, API Gateway, upload bucket) on the left of their lane, so user arrows arrive from the
  actors column through one vertical bus left of the region.
- The shared data store goes at the right end, between the lanes that use it, as a `row()`; connectors arrive on
  its top, left and bottom, never through its label.
- Shared services that every lane reads (Secrets Manager, KMS, alarms, SES) go in a `services` column at the
  right of the region, with no lines: name the consumer in their sublabel or in the notes.
- Cross-cloud sinks (BigQuery, a partner bucket) go in the right column inside their provider's group, reached
  by one line from the lane that writes to them.

## Routing rules

1. Decide channels before drawing: 10–20 px gaps between columns are where long connectors run (`hvh`, `vhv`).
2. A vertical connector must not cross a title: keep it right of the title text of every container it enters.
3. Fan-out with a bus. One trunk line, then short arrows. Never draw N long parallel arrows.
4. Collapse repeated things: five workers become one group with one arrow in and one out.
5. Connector labels: above horizontal runs; to the right of vertical runs with `anchor="start"`. If a label would
   cross a border, move it into the free corner of the target container.
6. Numbered circles (`num`) on the line replace long labels when the legend explains the flows.
7. User → API calls that skip the edge row go above the edge row, never through it.
8. Draw lines that must pass under titles before those groups (later elements paint on top), and only as a
   last resort; a title with `halo=True` covers a line cleanly.
9. Hubs: a node with three or more connectors takes them on the sides its label does not use. `node()` frees the
   top, left and right; `row()` frees top, left and bottom; `row(side="left")` frees top, right and bottom.
10. Two-way relations (request and callback) are one arrow with `start=True` and one label for both directions.
11. A connector to a whole container ends 5 px outside its border, at a point clear of its title.

## Sizing heuristics

- `tw(text, size, bold)` estimates width (±5%). Use it to place status tags after titles and to size legends.
- Row spacing in lists: 46–52 px for 28–32 px icons with one sublabel.
- `node()` needs about 16 px per label line and 15 px per sublabel line below the icon.
- A subnet that holds one row of icons with labels needs about 92 px; with chips below, about 200 px.

## Common mistakes the lint catches

- Arrow through a group title (shorten the title or move the lane).
- Arrow through its own node label (`node()` in a vertical chain; use `row()`).
- Label overlapping a neighbor's sublabel (increase spacing or shorten the sublabel).
- Label closer than 4 px to an icon (move it or shorten it).
- Text touching a container border, including numbered markers placed in the gap between two subnets.
- Element outside the canvas (grow the canvas; the page adds margins itself).
