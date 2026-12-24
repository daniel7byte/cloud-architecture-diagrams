#!/usr/bin/env python3
"""<System name> · cloud architecture diagram.

    python3 <skill>/scripts/icons.py add ... --dir docs/architecture/icons     # only the icons you draw
    python3 docs/architecture/diagram.py

Writes docs/architecture/architecture.{svg,html,png,drawio}. Never edit those files: change this script and rerun.
Starting point: Pattern A of references/layout.md (actors + CI/CD | cloud | externals + legend).
Replace every <placeholder> with facts from the survey (step 1 of SKILL.md).
"""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


def skill_scripts():
    """The skill's scripts/ folder: $ARCHDIAGRAM_SCRIPTS, else the nearest project install
    (.claude/skills or .agents/skills in this folder or a parent), else the user-level install."""
    if os.environ.get("ARCHDIAGRAM_SCRIPTS"):
        return pathlib.Path(os.environ["ARCHDIAGRAM_SCRIPTS"])
    rel = "cloud-architecture-diagrams/scripts/archdiagram.py"
    for base in [HERE, *HERE.parents, pathlib.Path.home()]:
        for sub in (".claude/skills", ".agents/skills", "skills"):
            if (base / sub / rel).is_file():
                return base / sub / rel.rsplit("/", 1)[0]
    sys.exit("archdiagram.py not found: set ARCHDIAGRAM_SCRIPTS to the skill's scripts/ folder")


sys.path.insert(0, str(skill_scripts()))
from archdiagram import ARROW, BLUE, INK, MUTED, Diagram  # noqa: E402

d = Diagram(
    1500, 820, key="arch",
    title="<System> · cloud architecture",
    subtitle="<entry> → <compute> → <data> · <region>",
    tag="<environment>",
    icons=HERE / "icons",
    notes=[("Purpose", "<what this diagram answers>"), ("Assumptions", "<what is illustrative or unknown>")],
    footer="Source: <infra/*.tf, .github/workflows/*.yml> · generated <YYYY-MM-DD>",
)

# ───────────── grid (decide first, then place content) ─────────────
CX, CY, CW, CH = 280, 20, 900, 780     # cloud / account
RX, RY, RW, RH = 300, 150, 860, 630    # region
VX, VY, VW, VH = 540, 190, 600, 560    # VPC (regional services column sits left of it, x 320..520)
EX = 1210                              # right column: externals + legend

# ───────────── left column: actors + CI/CD timeline ─────────────
d.node("aws-users", 60, 80, "Users", ["<who>"], size=40)
d.group(0, 200, 250, 600, "cicd", "CI/CD", icon="brand-githubactions")
steps = [("brand-github", "GitHub", ["<repo>", "<branch rules>"]),
         ("brand-githubactions", "GitHub Actions", ["<test · build>", "<deploy>"]),
         ("aws-iam-role", "OIDC role", ["no static keys"])]
for k, (ic, label, subs) in enumerate(steps):
    cy = 260 + k * 100
    d.row(ic, 30, cy, label, subs, size=32)
    if k < len(steps) - 1:
        d.arrow([(30, cy + 21), (30, cy + 79)], label=["push / PR", "assume role"][k], lx=40, ly=cy + 56,
                anchor="start", lcolor=MUTED)

# ───────────── cloud ─────────────
d.group(CX, CY, CW, CH, "aws-cloud", "AWS Cloud · <account>")
dns = d.node("aws-route53", 420, 80, "Route 53", ["<zone>"], size=40)
cdn = d.row("aws-cloudfront", 760, 80, "CloudFront", ["<domain>"], size=40)
d.arrow([(85, 80), dns.left], label="DNS", lcolor=INK)
d.arrow([dns.right, cdn.left])

d.group(RX, RY, RW, RH, "region", "<region>")
d.group(320, 190, 200, 300, "services", "Regional services")
for k, (ic, label, sub) in enumerate([("aws-s3", "S3", "<bucket purpose>"), ("aws-sqs", "SQS", "<queue>"),
                                      ("aws-secrets-manager", "Secrets Manager", "<secrets>")]):
    d.row(ic, 348, 240 + k * 50, label, sub, size=30)
d.group(320, 510, 200, 250, "security", "Security & audit")
for k, (ic, label, sub) in enumerate([("aws-iam", "IAM", "<roles>"), ("aws-cloudwatch", "CloudWatch", "<logs · alarms>"),
                                      ("aws-cloudtrail", "CloudTrail", "<audit>")]):
    d.row(ic, 348, 560 + k * 50, label, sub, size=30)

d.group(VX, VY, VW, VH, "vpc", "VPC <cidr>")
d.group(560, 240, 560, 110, "public-subnet", "Public subnets")
alb = d.icon("aws-alb", 900, 300, 34)
d.text(876, 297, "ALB", size=13, weight=600, color=INK, anchor="end")
d.text(876, 313, "<listener>", anchor="end")
d.group(560, 370, 560, 360, "private-subnet", "Private subnets")
app = d.icon("aws-ecs", 900, 440, 34)
d.text(924, 437, "<service>", size=13, weight=600, color=INK)      # label right: the queue enters from the left
d.text(924, 453, "<runtime · size>")
db = d.instance(848, 560, "aws-aurora-postgresql", "<database>", "WRITER", ["<backups>"])
d.arrow([cdn.bottom, (760, 220), (900, 220), alb.top])        # CloudFront -> ALB (enters below the VPC title)
d.arrow([alb.bottom, app.top])
d.arrow([app.bottom, db.top], label="SQL", lx=908, ly=520, anchor="start")
d.arrow([(520, 290), (530, 290), (530, 440), app.left])            # SQS -> service through the channel x=530

# ───────────── right column: externals + legend ─────────────
d.group(EX, 20, 290, 200, "external", "External services", icon="aws-internet")
for k, (ic, label, sub) in enumerate([("gen-api", "<provider>", "<what for>"), ("gen-mail", "<provider>", "<what for>")]):
    cy = 90 + k * 56
    d.row(ic, 1262, cy, label, sub, size=28)
    d.arrow([(1226, cy), (1243, cy)])
d.line(1226, 90, 1226, 146, color=ARROW, sw=1.6)
d.arrow([(1140, 440), (1195, 440), (1195, 118), (1226, 118)], end=False)   # egress from the VPC

d.group(EX, 240, 290, 560, "external", "Legend")
d.section(EX + 14, 284, "Groups")
for k, (label, kind) in enumerate([("AWS Cloud", "aws-cloud"), ("Region", "region"), ("VPC", "vpc"),
                                   ("Public subnet", "public-subnet"), ("Private subnet", "private-subnet"),
                                   ("Regional services", "services"), ("Security & audit", "security")]):
    d.legend_box(EX + 14, 308 + k * 22, label, kind)
d.section(EX + 14, 486, "Lines")
d.legend_line(EX + 14, 510, "request / data")
d.legend_line(EX + 14, 532, "deploy", color=BLUE, dashed=True)

if __name__ == "__main__":
    d.save(HERE / "architecture")
