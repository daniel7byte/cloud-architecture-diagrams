#!/usr/bin/env python3
"""Example: containerized web application on AWS across three Availability Zones.

    python3 scripts/icons.py preset aws-groups,aws-core,devops-brands --dir <icons dir>
    ICONS=<icons dir> python3 assets/examples/aws-web-app.py [output base]

Inside the published repository it needs no arguments: it uses examples/icons and writes
examples/aws-web-app/output/aws-web-app.{svg,html,png,drawio}. Names and CIDRs are illustrative.
"""
import os
import pathlib
import sys

NAME = "aws-web-app"
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))           # <skill>/assets/examples -> <skill>/scripts
REPO = next((p for p in HERE.parents if (p / "examples/icons").is_dir()), None)
ICONS = os.environ.get("ICONS") or (REPO / "examples/icons" if REPO else HERE / "icons")
OUT = sys.argv[1] if len(sys.argv) > 1 else (REPO / f"examples/{NAME}/output/{NAME}" if REPO else NAME)
from archdiagram import ARROW, BLUE, GREEN, INK, MUTED, Diagram, tw  # noqa: E402

d = Diagram(
    1820, 932, key="web",
    title="Web application on AWS · three Availability Zones",
    subtitle="Route 53 → CloudFront + WAF → ALB → ECS on Fargate → Aurora PostgreSQL + ElastiCache · us-east-1",
    tag="Reference architecture",
    icons=ICONS,
    notes=[("Request path", "DNS in Route 53, TLS and caching in CloudFront with a WAF web ACL, then the ALB spreads "
                            "requests over ECS tasks running in the three AZs."),
           ("Resilience", "Every tier runs in three AZs: ALB nodes, Fargate tasks, an Aurora writer with two readers "
                          "(automatic failover) and a Multi-AZ ElastiCache replication group."),
           ("Security", "Only the public subnets are reachable from the internet. Tasks reach AWS APIs through IAM task "
                        "roles, secrets come from Secrets Manager and CI deploys with GitHub OIDC (no static keys).")],
    footer="Example generated with the cloud-architecture-diagrams skill · names and CIDR blocks are illustrative",
)

# ───────────── geometry ─────────────
AX, AY, AW, AH = 280, 20, 1170, 900          # AWS Cloud
RX, RY, RW, RH = 300, 180, 1130, 720         # Region
VX, VY, VW, VH = 580, 218, 744, 624          # VPC
ZW, ZY, ZH = 232, 280, 550                   # Availability Zones
ZX = [596 + i * (ZW + 8) for i in range(3)]
SW = ZW - 14                                 # subnet width
BUS = 262                                    # CloudFront -> ALB bus, between VPC title and AZ tops
EDGE = 104                                   # icon row of the global edge services
PUB, APP, DATA = 306, 408, 618               # subnet tops

# ───────────── left column: users + CI/CD ─────────────
d.node("aws-users", 60, EDGE, "Users", ["browser · mobile"], size=40)

d.group(0, 210, 250, 700, "cicd", "CI/CD · GitHub to AWS", icon="brand-githubactions")
steps = [("brand-github", "GitHub", ["app + infra repos", "PR review · branch rules"]),
         ("brand-githubactions", "GitHub Actions", ["test · build · scan", "image per commit"]),
         ("aws-iam-role", "OIDC deploy role", ["short-lived credentials", "no static keys"]),
         ("brand-terraform", "Terraform", ["plan on PR", "apply on merge"]),
         ("aws-ecs", "ECS deploy", ["rolling update", "circuit breaker"])]
conn = ["push / PR", "assume role", "credentials", "task definition"]
for k, (ic, label, subs) in enumerate(steps):
    cy = 270 + k * 100
    d.row(ic, 30, cy, label, subs, size=32)
    if k < len(conn):
        d.arrow([(30, cy + 21), (30, cy + 79)], label=conn[k], lx=40, ly=cy + 56, anchor="start", lcolor=MUTED)
d.section(14, 790, "Environments", w=222)
d.table(14, 818, ["TRIGGER", "TERRAFORM", "ENV"], [("PR", "plan", "—"), ("main", "apply", "staging"),
                                                   ("tag v*", "apply", "prod")], [0, 72, 160])

# ───────────── AWS Cloud, edge row ─────────────
d.group(AX, AY, AW, AH, "aws-cloud", "AWS Cloud · production account")
r53 = d.node("aws-route53", 440, EDGE, "Route 53", ["DNS · alias records"], size=40)
cf = d.row("aws-cloudfront", 840, EDGE, "CloudFront", ["CDN · TLS via ACM", "origins: ALB · S3"], size=40)
d.row("aws-waf", 1040, EDGE, "AWS WAF", ["web ACL · managed rules"], size=32)
d.row("aws-shield", 1250, EDGE, "Shield Standard", ["L3/L4 DDoS protection"], size=32)
d.line(974, EDGE, 1019, EDGE, color=ARROW, sw=1.4, dash="3 3")
d.text(996, EDGE - 6, "attached", anchor="middle", halo=True, size=10.5)

# users -> DNS (1) and -> CloudFront over the top (2)
d.arrow([(85, EDGE), r53.left])
d.num(250, EDGE, 1)
d.text(250, EDGE - 16, "DNS", anchor="middle", color=INK, weight=600)
d.arrow([(60, EDGE - 25), (60, 60), (840, 60), cf.top], label="HTTPS", lx=180, ly=54, lcolor=INK, lweight=600)
d.num(380, 60, 2)

# ───────────── Region, VPC, AZs ─────────────
d.group(RX, RY, RW, RH, "region", "us-east-1 · N. Virginia")
d.group(VX, VY, VW, VH, "vpc", "VPC 10.0.0.0/16")

lanes = []
for i, z in enumerate("abc"):
    zx = ZX[i]
    sx = zx + 7
    lane = sx + 160
    lanes.append(lane)
    d.group(zx, ZY, ZW, ZH, "az", f"AZ us-east-1{z}", size=12)
    # public subnet: NAT gateway (left) + ALB node (on the lane, label to its left)
    d.group(sx, PUB, SW, 92, "public-subnet", "Public subnet", isize=20, size=11.5)
    d.row("aws-nat-gateway", sx + 28, PUB + 58, "NAT GW", "egress", size=30)
    d.icon("aws-alb", lane, PUB + 58, 32)
    d.text(lane - 22, PUB + 56, "ALB", size=13, weight=600, color=INK, anchor="end")
    d.text(lane - 22, PUB + 72, "node", anchor="end")
    # private app subnet: ECS service on the lane, task chips on the left
    d.group(sx, APP, SW, 200, "private-subnet", "App subnet", isize=20, size=11.5)
    d.icon("aws-fargate", lane, APP + 50, 32)
    d.text(lane - 22, APP + 48, "ECS · Fargate", size=13, weight=600, color=INK, anchor="end")
    d.text(lane - 22, APP + 64, "service tasks", anchor="end")
    chips = [("web · 2 tasks", True), ("api · 2 tasks", True),
             ("worker · 1 task", True) if i == 0 else ("worker · 0", False)]
    for k, (label, on) in enumerate(chips):
        d.chip(sx + 8, APP + 82 + k * 26, label, icon="aws-ecs", on=on, w=128)
    # private data subnet: Aurora instance + ElastiCache node
    d.group(sx, DATA, SW, 200, "private-subnet", "Data subnet", isize=20, size=11.5)
    if i == 0:
        d.instance(sx + 8, DATA + 28, "aws-aurora-postgresql", "Aurora PG", "WRITER", ["PITR 35 days", "encrypted (KMS)"])
    else:
        d.instance(sx + 8, DATA + 28, "aws-aurora-postgresql", "Aurora PG", "READER", ["read scaling", "failover target"],
                   state="replica")
    d.icon("aws-elasticache", lane, DATA + 60, 32)
    d.text(lane, DATA + 94, "ElastiCache", size=12, weight=600, color=INK, anchor="middle")
    d.text(lane, DATA + 109, "primary" if i == 0 else "replica", anchor="middle")
    # lane arrows: ALB -> tasks -> cache, tasks -> database
    d.arrow([(lane, PUB + 79), (lane, APP + 29)])
    d.arrow([(lane, APP + 71), (lane, DATA + 39)])
    d.arrow([(sx + 106, APP + 82 + 3 * 26 - 1), (sx + 106, DATA + 23)])

d.text(VX + 16, VY + VH + 30, "Aurora keeps six copies of the cluster volume across the three AZs · ElastiCache Multi-AZ "
                              "with automatic failover", size=11.5, color=MUTED)

# CloudFront -> ALB nodes (3), entering the VPC through a bus above the AZs
d.arrow([cf.bottom, (840, BUS)], end=False)
d.line(lanes[0], BUS, lanes[2], BUS, color=ARROW, sw=1.6)
for lane in lanes:
    d.arrow([(lane, BUS), (lane, PUB + 37)])
d.num(840, 158, 3)
d.text(856, 162, "origin requests", color=INK, weight=600, halo=True)
d.num(lanes[0] + 17, APP + 22, 4)                 # inside the subnet, beside the lane
d.num(ZX[0] + 7 + 106, APP + 180, 5)

# Internet gateway attached to the VPC; egress to external services
d.line(VX + VW, PUB + 58, 1352, PUB + 58, color=ARROW, sw=1.4)
d.icon("aws-internet-gateway", 1370, PUB + 58, 32)
d.text(1370, PUB + 94, "Internet", size=12, weight=600, color=INK, anchor="middle")
d.text(1370, PUB + 108, "gateway", size=12, weight=600, color=INK, anchor="middle")

# ───────────── regional services (left of the VPC) ─────────────
d.group(320, 220, 240, 380, "services", "Regional services")
reg = [("aws-s3", "S3", "static assets · uploads"), ("aws-ecr", "ECR", "container images"),
       ("aws-sqs", "SQS", "jobs queue + DLQ"), ("aws-eventbridge", "EventBridge", "scheduler → jobs"),
       ("aws-ses", "SES", "transactional email"), ("aws-secrets-manager", "Secrets Manager", "DB credentials · rotation"),
       ("aws-kms", "KMS", "customer managed keys")]
ry = {}
for k, (ic, label, sub) in enumerate(reg):
    ry[ic] = 270 + k * 48
    d.row(ic, 348, ry[ic], label, sub, size=30)

d.group(320, 616, 240, 268, "security", "Security & audit")
for k, (ic, label, sub) in enumerate([("aws-iam", "IAM", "task roles · least privilege"),
                                      ("aws-guardduty", "GuardDuty", "threat detection"),
                                      ("aws-cloudtrail", "CloudTrail", "API audit log"),
                                      ("aws-cloudwatch", "CloudWatch", "logs · metrics · alarms")]):
    d.row(ic, 348, 668 + k * 52, label, sub, size=30)

# workers poll SQS (6): channel x=570 between the services column and the VPC
wy = APP + 82 + 2 * 26 + 11
d.arrow([(562, ry["aws-sqs"]), (570, ry["aws-sqs"]), (570, wy), (ZX[0] + 7 + 6, wy)])
d.num(570, (ry["aws-sqs"] + wy) / 2, 6)
# CI pushes images to ECR (7)
d.arrow([(252, 370), (266, 370), (266, ry["aws-ecr"]), (326, ry["aws-ecr"])], color=BLUE, dashed=True)
d.num(266, 345, 7, BLUE)

# ───────────── right column: external services + legend ─────────────
EX = 1480
d.group(EX, 20, 330, 214, "external", "External services", icon="aws-internet", sub="reached through NAT → IGW")
ext = [("brand-stripe", "Stripe", "payments API"), ("brand-auth0", "Auth0", "customer identity · OIDC"),
       ("gen-api", "Partner APIs", "webhooks · REST")]
for k, (ic, label, sub) in enumerate(ext):
    cy = 92 + k * 50
    d.row(ic, 1540, cy, label, sub, size=28)
    d.arrow([(1465, cy), (1521, cy)])
d.line(1465, 92, 1465, PUB + 58, color=ARROW, sw=1.6)
d.arrow([(1392, PUB + 58), (1465, PUB + 58)], end=False)

LY = 260
d.group(EX, LY, 330, 660, "external", "Legend")
d.section(EX + 14, LY + 44, "Request and data flows")
flows = ["DNS resolution in Route 53", "HTTPS to CloudFront (WAF inspects)", "Origin requests to the ALB nodes",
         "ALB → ECS tasks in each AZ", "Tasks → Aurora and ElastiCache", "Workers poll the SQS jobs queue",
         "CI pushes signed images to ECR"]
for k, f in enumerate(flows):
    d.legend_num(EX + 14, LY + 70 + k * 23, k + 1, f, color=BLUE if k == 6 else ARROW)
y = LY + 248
x = d.legend_line(EX + 14, y, "request / data")
d.legend_line(x, y, "deploy", color=BLUE, dashed=True)
d.section(EX + 14, LY + 284, "Groups")
rows = [(("AWS Cloud", "aws-cloud"), ("Region", "region")), (("VPC", "vpc"), ("Availability Zone", "az")),
        (("Public subnet", "public-subnet"), ("Private subnet", "private-subnet")),
        (("Regional services", "services"), ("Security & audit", "security"))]
for k, row in enumerate(rows):
    for j, (label, kind) in enumerate(row):
        d.legend_box(EX + 14 + j * 156, LY + 310 + k * 24, label, kind)
d.section(EX + 14, LY + 420, "States")
w = d.pill(EX + 14 + (tw("WRITER", 10.5, True) + 14) / 2, LY + 434, "WRITER", "solid", GREEN)
d.text(EX + 14 + w + 8, LY + 447, "single writer", color=INK)
w = d.pill(EX + 170 + (tw("READER", 10.5, True) + 14) / 2, LY + 434, "READER", "outline", "#147EBA")
d.text(EX + 170 + w + 8, LY + 447, "read replica", color=INK)
d.chip(EX + 14, LY + 464, "running", icon="aws-ecs", on=True, w=90)
d.text(EX + 112, LY + 479, "tasks running", color=INK)
d.chip(EX + 14, LY + 494, "scaled to 0", icon="aws-ecs", on=False, w=90)
d.text(EX + 112, LY + 509, "idle in this AZ", color=INK)
d.section(EX + 14, LY + 548, "Notes")
d.lines(EX + 14, LY + 572, ["Global services (Route 53, CloudFront, WAF,", "Shield) sit outside the Region box.",
                            "One worker runs in AZ a; others scale to zero."], dy=15, size=11.5, color=INK)

if __name__ == "__main__":
    d.save(OUT)
