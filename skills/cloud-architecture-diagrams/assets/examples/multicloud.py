#!/usr/bin/env python3
"""Example: one Kubernetes application on AWS (active), Google Cloud (warm standby) and Azure (cold standby).

    python3 scripts/icons.py preset aws-groups,aws-core,gcp-core,azure-core,cloud-logos,devops-brands --dir <icons dir>
    ICONS=<icons dir> python3 assets/examples/multicloud.py [output base]

In the published repository it needs no arguments: it reads examples/icons and writes
examples/multicloud/output/multicloud.{svg,html,png,drawio}.

Shows the same visual language across providers: each cloud uses its own container presets and official
icons, and every cloud is laid out on the same grid so the three columns read side by side.
"""
import os
import pathlib
import sys

NAME = "multicloud"
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))           # <skill>/assets/examples -> <skill>/scripts
REPO = next((p for p in HERE.parents if (p / "examples/icons").is_dir()), None)
ICONS = os.environ.get("ICONS") or (REPO / "examples/icons" if REPO else HERE / "icons")
OUT = sys.argv[1] if len(sys.argv) > 1 else (REPO / f"examples/{NAME}/output/{NAME}" if REPO else NAME)
from archdiagram import AMBER, ARROW, BLUE, GREEN, INK, MUTED, Diagram, tw  # noqa: E402

d = Diagram(
    1620, 850, key="mc",
    title="One application, three clouds",
    subtitle="Cloudflare in front · AWS active · Google Cloud warm standby · Azure cold standby · same Helm chart everywhere",
    tag="Multicloud example",
    icons=ICONS,
    footer="Example generated with the cloud-architecture-diagrams skill · names and CIDR blocks are illustrative",
)

CW, CY, CH = 460, 150, 534                   # cloud columns
CLOUDS = [
    dict(x=200, kind="aws-cloud", title="AWS", pool="AWS", status=("ACTIVE", GREEN), region=("region", "us-east-1"),
         net=("vpc", "VPC 10.0.0.0/16"), lb=("aws-alb", "ALB", "TLS · 3 AZs"),
         k8s=("aws-eks", "EKS", "3 AZs · Karpenter"), chips=[("web · 6", True), ("api · 6", True), ("worker · 2", True)],
         db=("aws-aurora-postgresql", "Aurora PG", "WRITER", "primary", ["PITR · 3 AZs"]),
         svc=[("aws-ecr", "Registry", "ECR"), ("aws-s3", "Objects", "S3 · versioned"),
              ("aws-secrets-manager", "Secrets", "Secrets Manager")], chip_icon="aws-eks"),
    dict(x=680, kind="gcp", title="Google Cloud", pool="GCP", status=("WARM STANDBY", AMBER), region=("gcp-region", "us-central1"),
         net=("gcp-vpc", "VPC 10.20.0.0/16"), lb=("gcp-load-balancing", "Cloud LB", "Cloud Armor"),
         k8s=("gcp-gke", "GKE", "regional · 25%"), chips=[("web · 2", True), ("api · 2", True), ("worker · 0", False)],
         db=("gcp-cloud-sql", "Cloud SQL", "REPLICA", "replica", ["read only"]),
         svc=[("gcp-artifact-registry", "Registry", "Artifact Registry"), ("gcp-cloud-storage", "Objects", "Cloud Storage"),
              ("gcp-secret-manager", "Secrets", "Secret Manager")], chip_icon="gcp-gke"),
    dict(x=1160, kind="azure", title="Microsoft Azure", pool="Azure", status=("COLD STANDBY", "#545B64"),
         region=("azure-region", "eastus2"), net=("azure-vnet", "VNet 10.30.0.0/16"),
         lb=("azure-application-gateway", "App Gateway", "WAF v2"),
         k8s=("azure-aks", "AKS", "scaled to zero"), chips=[("web · 0", False), ("api · 0", False), ("worker · 0", False)],
         db=("azure-postgresql", "Azure PG", "STANDBY", "standby", ["restored daily"]),
         svc=[("azure-container-registry", "Registry", "ACR"), ("azure-storage-account", "Objects", "Storage account"),
              ("azure-key-vault", "Secrets", "Key Vault")], chip_icon="azure-aks"),
]

# ───────────── users + global edge ─────────────
d.node("aws-users", 90, 52, "Users", size=36)
d.arrow([(113, 52), (195, 52)], label="HTTPS", lx=154, ly=44, lcolor=INK, lweight=600)
d.group(200, 20, 1420, 90, "edge", "Global edge · Cloudflare", icon="logo-cloudflare",
        sub="DNS · WAF · CDN · health-checked origin pools")

lanes = []
for c in CLOUDS:
    x0, lane = c["x"], c["x"] + 206
    lanes.append(lane)
    # provider > region > network, all titles kept left of the lane at x0 + 206
    d.group(x0, CY, CW, CH, c["kind"], c["title"])
    label, col = c["status"]
    d.status(x0 + CW - 10 - (tw(label, 11.5, True) + 18), CY + 6, label, col)
    d.group(x0 + 12, CY + 34, CW - 24, CH - 46, c["region"][0], c["region"][1])
    d.group(x0 + 24, CY + 68, 250, CH - 90, c["net"][0], c["net"][1])
    # lane: load balancer -> cluster -> database, labels to the left of the lane
    ic, name, sub = c["lb"]
    d.icon(ic, lane, 280, 34)
    d.text(lane - 24, 277, name, size=13, weight=600, color=INK, anchor="end")
    d.text(lane - 24, 293, sub, anchor="end")
    ic, name, sub = c["k8s"]
    d.icon(ic, lane, 372, 34)
    d.text(lane - 24, 369, name, size=13, weight=600, color=INK, anchor="end")
    d.text(lane - 24, 385, sub, anchor="end")
    for k, (chip, on) in enumerate(c["chips"]):
        d.chip(x0 + 36, 404 + k * 26, chip, icon=c["chip_icon"], on=on, w=132)
    ic, name, role, state, subs = c["db"]
    d.instance(lane - 52, 520, ic, name, role, subs, state=state)
    d.arrow([(lane, 302), (lane, 350)])
    d.arrow([(lane, 394), (lane, 515)])
    # managed services column
    d.group(x0 + 290, CY + 68, 158, 180, "services", "Managed services")
    for k, (ic, name, sub) in enumerate(c["svc"]):
        d.row(ic, x0 + 312, 272 + k * 46, name, sub, size=28)
    # pool + entry from the edge
    active = c is CLOUDS[0]
    d.text(lane + 12, 86, f"{c['pool']} pool", size=12, weight=600, color=INK)
    d.text(lane + 12, 101, "weight 100" if active else "disabled", color=GREEN if active else AMBER, weight=600)
    d.arrow([(lane, 110), (lane, 258)], color=INK if active else BLUE, dashed=not active, sw=2 if active else 1.6,
            label="100%" if active else "failover", lx=lane + 8, ly=134, anchor="start", lweight=600)

# database replication between clouds
y = 590
d.arrow([(lanes[0] + 57, y), (lanes[1] - 57, y)], color=GREEN, sw=2.2)
d.arrow([(lanes[1] + 57, y), (lanes[2] - 57, y)], color=AMBER, dashed=True)
# labels sit in the free corner of the receiving network, left of the target card (never on a border)
d.lines(CLOUDS[1]["x"] + 32, y - 22, ["logical replication", "p99 < 30 s"], dy=14, size=11, color=GREEN, weight=600)
d.lines(CLOUDS[2]["x"] + 32, y - 22, ["daily dump", "→ restore"], dy=14, size=11, color=AMBER, weight=600)

# ───────────── GitOps band ─────────────
d.group(200, 708, 1420, 130, "cicd", "GitOps · one Helm chart, three clusters", icon="brand-argo")
y = 784
d.row("brand-github", 236, y, "GitHub", ["app + GitOps repos"], size=32)
d.arrow([(372, y), (430, y)])
d.row("brand-githubactions", 456, y, "GitHub Actions", ["build · test · sign"], size=32)
d.arrow([(592, y), (650, y)])
for k, ic in enumerate(["aws-ecr", "gcp-artifact-registry", "azure-container-registry"]):
    d.icon(ic, 676 + k * 36, y, 28)
d.text(778, y - 3, "Registries", size=13, weight=600, color=INK)
d.lines(778, y + 13, ["same signed image", "pushed to all three"], dy=14.5)
d.arrow([(908, y), (958, y)])
d.row("brand-argo", 984, y, "Argo CD per cluster", ["same chart · values per cloud"], size=32)
d.row("brand-terraform", 1330, y, "Terraform", ["one module per provider", "plan on PR · apply on merge"], size=32)

# ───────────── legend (left column) ─────────────
d.group(0, 150, 180, 688, "external", "Legend")
d.section(12, 190, "Containers")
for k, (label, kind) in enumerate([("AWS Cloud", "aws-cloud"), ("Google Cloud", "gcp"), ("Azure", "azure"),
                                   ("AWS region", "region"), ("GCP region", "gcp-region"), ("Azure region", "azure-region"),
                                   ("AWS VPC", "vpc"), ("GCP VPC", "gcp-vpc"), ("Azure VNet", "azure-vnet"),
                                   ("Managed services", "services"), ("Edge (third party)", "edge")]):
    d.legend_box(12, 216 + k * 22, label, kind)
d.section(12, 480, "Lines")
d.legend_line(12, 504, "active traffic", INK)
d.legend_line(12, 526, "failover only", BLUE, dashed=True)
d.legend_line(12, 548, "replication", GREEN)
d.legend_line(12, 570, "scheduled copy", AMBER, dashed=True)
d.section(12, 606, "States")
for k, (s, col) in enumerate([("ACTIVE", GREEN), ("WARM STANDBY", AMBER), ("COLD STANDBY", "#545B64")]):
    d.status(12, 618 + k * 26, s, col)
d.chip(12, 702, "running", on=True, w=74)
d.chip(92, 702, "scaled to 0", on=False, w=80)
d.lines(12, 752, ["Every cloud uses the", "same grid: entry, cluster", "and database on one lane,", "managed services right."],
        dy=15, size=11, color=MUTED)

if __name__ == "__main__":
    d.save(OUT)
