#!/usr/bin/env python3
"""Find, download and catalog official cloud architecture icons (AWS, Google Cloud, Azure) and brand logos.

    icons.py search <query> [--provider aws|gcp|azure|brand|iconify|all]
    icons.py add <provider> <id-or-query> [--as NAME] [--dir DIR] [--color HEX]
    icons.py preset <aws-groups|aws-core|gcp-core|azure-core|cloud-logos|devops-brands> [--dir DIR]
    icons.py list [--dir DIR]
    icons.py prune page.svg [more.svg ...] --dir DIR [--yes]   # drop icons no diagram uses
    icons.py refresh                      # re-download the cached icon packages

Providers (official sources only):
    aws      AWS Architecture Icons package (ZIP discovered on aws.amazon.com/architecture/icons)
    gcp      Google Cloud icons package (cloud.google.com/icons)
    azure    Azure Public Service Icons package (learn.microsoft.com/azure/architecture/icons)
    brand    Simple Icons (CC0 SVGs, official brand hex applied automatically)
    iconify  any Iconify collection by id: logos:kubernetes (multicolor brand logos, CC0),
             lucide:server or tabler:database (generic pictograms, pass --color)

Packages are cached in $XDG_CACHE_HOME/cloud-architecture-diagrams (default ~/.cache/...). Every icon written
gets a row in <dir>/SOURCES.md (file, provider, origin, terms, date). Default --dir: ./icons.
Override package locations with AWS_ICONS_ZIP / GCP_ICONS_ZIP / AZURE_ICONS_ZIP (local path or URL).

Standard library only (Python 3.9+). Downloaded archives are read in place, never extracted.
"""
import argparse
import datetime
import io
import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import zipfile

UA = "cloud-architecture-diagrams-skill (+https://github.com/daniel7byte/cloud-architecture-diagrams)"
CACHE = pathlib.Path(os.environ.get("XDG_CACHE_HOME", pathlib.Path.home() / ".cache")) / "cloud-architecture-diagrams"

AWS_PAGE = "https://aws.amazon.com/architecture/icons/"
GCP_ZIP = "https://cloud.google.com/static/icons/files/google-cloud-icons.zip"
AZURE_PAGE = "https://learn.microsoft.com/en-us/azure/architecture/icons/"
SI_CDN = "https://cdn.jsdelivr.net/npm/simple-icons@{v}/"
ICONIFY = "https://api.iconify.design"

TERMS = {
    "aws": "AWS Architecture Icons, https://aws.amazon.com/architecture/icons/ (use in architecture diagrams)",
    "gcp": "Google Cloud icons, https://cloud.google.com/icons",
    "azure": "Azure icons, https://learn.microsoft.com/azure/architecture/icons/ (see terms on that page)",
    "brand": "Simple Icons (CC0-1.0); the mark is a trademark of its owner",
}

# Common abbreviations -> words that appear in official file names
ALIASES = {
    "eks": "elastic kubernetes service", "ecs": "elastic container service", "ecr": "elastic container registry",
    "s3": "simple storage service", "sqs": "simple queue service", "sns": "simple notification service",
    "ses": "simple email service", "rds": "rds", "alb": "application load balancer", "nlb": "network load balancer",
    "elb": "elastic load balancing", "iam": "identity and access management", "kms": "key management service",
    "acm": "certificate manager", "nat": "nat gateway", "igw": "internet gateway", "msk": "managed streaming for apache kafka",
    "apigw": "api gateway", "ddb": "dynamodb", "sfn": "step functions", "ssm": "systems manager", "cfn": "cloudformation",
    "gke": "google kubernetes engine", "gcs": "cloud storage", "gce": "compute engine", "aks": "kubernetes services",
    "vm": "virtual machine", "tgw": "transit gateway", "r53": "route 53", "route53": "route 53",
    "oidc": "temporary security credential", "sts": "sts", "cognito": "cognito", "lambda": "lambda",
    "dlq": "queue", "cron": "eventbridge scheduler", "scheduler": "eventbridge scheduler",
    "bucket": "bucket", "table": "table", "alarm": "alarm", "role": "role",
}

# name -> (provider, exact id). AWS ids are file stems inside the package (size suffix added automatically).
PRESETS = {
    "aws-groups": {
        "group-aws-cloud": ("aws", "group:AWS-Cloud-logo"), "group-aws-account": ("aws", "group:AWS-Account"),
        "group-region": ("aws", "group:Region"), "group-vpc": ("aws", "group:Virtual-private-cloud-VPC"),
        "group-public-subnet": ("aws", "group:Public-subnet"), "group-private-subnet": ("aws", "group:Private-subnet"),
        "group-auto-scaling": ("aws", "group:Auto-Scaling-group"),
        "group-corporate-data-center": ("aws", "group:Corporate-data-center"),
        "group-ec2-instance-contents": ("aws", "group:EC2-instance-contents"),
    },
    "aws-core": {
        "aws-users": ("aws", "res:Users"), "aws-client": ("aws", "res:Client"), "aws-mobile-client": ("aws", "res:Mobile-client"),
        "aws-internet": ("aws", "res:Internet"), "aws-office-building": ("aws", "res:Office-building"),
        "aws-generic-application": ("aws", "res:Generic-Application"), "aws-email": ("aws", "res:Email"),
        "aws-route53": ("aws", "arch:Amazon-Route-53"), "aws-cloudfront": ("aws", "arch:Amazon-CloudFront"),
        "aws-waf": ("aws", "arch:AWS-WAF"), "aws-shield": ("aws", "arch:AWS-Shield"),
        "aws-acm": ("aws", "arch:AWS-Certificate-Manager"), "aws-api-gateway": ("aws", "arch:Amazon-API-Gateway"),
        "aws-elb": ("aws", "arch:Elastic-Load-Balancing"),
        "aws-alb": ("aws", "res:Elastic-Load-Balancing_Application-Load-Balancer"),
        "aws-nlb": ("aws", "res:Elastic-Load-Balancing_Network-Load-Balancer"),
        "aws-nat-gateway": ("aws", "res:Amazon-VPC_NAT-Gateway"), "aws-internet-gateway": ("aws", "res:Amazon-VPC_Internet-Gateway"),
        "aws-vpc-endpoints": ("aws", "res:Amazon-VPC_Endpoints"), "aws-vpn-connection": ("aws", "res:Amazon-VPC_VPN-Connection"),
        "aws-transit-gateway": ("aws", "arch:AWS-Transit-Gateway"), "aws-direct-connect": ("aws", "arch:AWS-Direct-Connect"),
        "aws-ec2": ("aws", "arch:Amazon-EC2"), "aws-ec2-instance": ("aws", "res:Amazon-EC2_Instance"),
        "aws-ec2-auto-scaling": ("aws", "arch:Amazon-EC2-Auto-Scaling"),
        "aws-lambda": ("aws", "arch:AWS-Lambda"), "aws-lambda-function": ("aws", "res:AWS-Lambda_Lambda-Function"),
        "aws-ecs": ("aws", "arch:Amazon-Elastic-Container-Service"), "aws-fargate": ("aws", "arch:AWS-Fargate"),
        "aws-eks": ("aws", "arch:Amazon-Elastic-Kubernetes-Service"), "aws-ecr": ("aws", "arch:Amazon-Elastic-Container-Registry"),
        "aws-s3": ("aws", "arch:Amazon-Simple-Storage-Service"), "aws-s3-bucket": ("aws", "res:Amazon-Simple-Storage-Service_Bucket"),
        "aws-rds": ("aws", "arch:Amazon-RDS"), "aws-aurora": ("aws", "arch:Amazon-Aurora"),
        "aws-aurora-postgresql": ("aws", "res:Amazon-Aurora-PostgreSQL-Instance"),
        "aws-aurora-mysql": ("aws", "res:Amazon-Aurora-MySQL-Instance"), "aws-rds-proxy": ("aws", "res:Amazon-RDS-Proxy-Instance"),
        "aws-dynamodb": ("aws", "arch:Amazon-DynamoDB"), "aws-elasticache": ("aws", "arch:Amazon-ElastiCache"),
        "aws-opensearch": ("aws", "arch:Amazon-OpenSearch-Service"),
        "aws-sqs": ("aws", "arch:Amazon-Simple-Queue-Service"), "aws-sns": ("aws", "arch:Amazon-Simple-Notification-Service"),
        "aws-eventbridge": ("aws", "arch:Amazon-EventBridge"), "aws-step-functions": ("aws", "arch:AWS-Step-Functions"),
        "aws-msk": ("aws", "arch:Amazon-Managed-Streaming-for-Apache-Kafka"),
        "aws-kinesis-data-streams": ("aws", "arch:Amazon-Kinesis-Data-Streams"),
        "aws-ses": ("aws", "arch:Amazon-Simple-Email-Service"),
        "aws-iam": ("aws", "arch:AWS-Identity-and-Access-Management"), "aws-iam-role": ("aws", "res:AWS-Identity-Access-Management_Role"),
        "aws-kms": ("aws", "arch:AWS-Key-Management-Service"), "aws-secrets-manager": ("aws", "arch:AWS-Secrets-Manager"),
        "aws-cognito": ("aws", "arch:Amazon-Cognito"), "aws-guardduty": ("aws", "arch:Amazon-GuardDuty"),
        "aws-cloudwatch": ("aws", "arch:Amazon-CloudWatch"), "aws-cloudwatch-logs": ("aws", "res:Amazon-CloudWatch_Logs"),
        "aws-cloudtrail": ("aws", "arch:AWS-CloudTrail"), "aws-systems-manager": ("aws", "arch:AWS-Systems-Manager"),
        "aws-cloudformation": ("aws", "arch:AWS-CloudFormation"), "aws-backup": ("aws", "arch:AWS-Backup"),
        "aws-codepipeline": ("aws", "arch:AWS-CodePipeline"), "aws-codebuild": ("aws", "arch:AWS-CodeBuild"),
        "aws-bedrock": ("aws", "arch:Amazon-Bedrock"), "aws-sagemaker": ("aws", "arch:Amazon-SageMaker"),
        "aws-athena": ("aws", "arch:Amazon-Athena"), "aws-glue": ("aws", "arch:AWS-Glue"), "aws-redshift": ("aws", "arch:Amazon-Redshift"),
    },
    "gcp-core": {f"gcp-{k}": ("gcp", v) for k, v in {
        "gke": "google_kubernetes_engine", "cloud-run": "cloud_run", "cloud-functions": "cloud_functions",
        "compute-engine": "compute_engine", "cloud-sql": "cloud_sql", "spanner": "cloud_spanner", "firestore": "firestore",
        "bigquery": "bigquery", "cloud-storage": "cloud_storage", "pubsub": "pubsub", "memorystore": "memorystore",
        "artifact-registry": "artifact_registry", "cloud-build": "cloud_build", "load-balancing": "cloud_load_balancing",
        "cloud-armor": "cloud_armor", "cloud-cdn": "cloud_cdn", "cloud-dns": "cloud_dns", "cloud-nat": "cloud_nat",
        "vpc": "virtual_private_cloud", "cloud-vpn": "cloud_vpn", "cloud-router": "cloud_router",
        "interconnect": "cloud_interconnect", "iam": "identity_and_access_management", "kms": "key_management_service",
        "secret-manager": "secret_manager", "monitoring": "cloud_monitoring", "logging": "cloud_logging",
        "datastream": "datastream", "dataflow": "dataflow", "project": "project", "vertex-ai": "vertexai", "apigee": "apigee_api_platform",
        "scheduler": "cloud_scheduler", "workflows": "workflows", "eventarc": "eventarc"}.items()},
    "azure-core": {f"azure-{k}": ("azure", v) for k, v in {
        "virtual-machine": "Virtual-Machine", "aks": "Kubernetes-Services", "app-service": "App-Services",
        "functions": "Function-Apps", "container-apps": "Container-Apps-Environments", "storage-account": "Storage-Accounts",
        "sql-database": "SQL-Database", "cosmos-db": "Azure-Cosmos-DB", "postgresql": "Azure-Database-PostgreSQL-Server",
        "cache-redis": "Cache-Redis", "service-bus": "Azure-Service-Bus", "event-hubs": "Event-Hubs",
        "vnet": "Virtual-Networks", "subnet": "Subnet", "load-balancer": "Load-Balancers",
        "application-gateway": "Application-Gateways", "front-door": "Front-Door-and-CDN-Profiles",
        "firewall": "Firewalls", "key-vault": "Key-Vaults", "entra-managed-identities": "Entra-Managed-Identities", "monitor": "Monitor",
        "container-registry": "Container-Registries", "api-management": "API-Management-Services",
        "resource-group": "Resource-Groups", "subscription": "Subscriptions"}.items()},
    "cloud-logos": {f"logo-{k}": ("iconify", f"logos:{v}") for k, v in {
        "aws": "aws", "google-cloud": "google-cloud", "azure": "microsoft-azure", "kubernetes": "kubernetes",
        "cloudflare": "cloudflare-icon", "digitalocean": "digital-ocean-icon", "ibm": "ibm", "heroku": "heroku-icon"}.items()},
    "devops-brands": {f"brand-{s}": ("brand", s) for s in (
        "github", "githubactions", "gitlab", "bitbucket", "terraform", "pulumi", "kubernetes", "helm", "argo", "docker",
        "datadog", "grafana", "prometheus", "opentelemetry", "newrelic", "sentry", "cloudflare", "googlecloud",
        "postgresql", "mysql", "redis", "mongodb", "apachekafka", "rabbitmq", "nginx", "vercel", "nextdotjs",
        "nodedotjs", "python", "go", "pagerduty", "okta", "auth0", "stripe")},
}


# ───────────────────────────── network & cache ─────────────────────────────
def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def cached(name, producer, refresh=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / name
    if refresh or not p.exists() or p.stat().st_size == 0:
        data = producer()
        tmp = p.with_suffix(p.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(p)
    return p


def discover_zip(page, pattern):
    text = fetch(page, 60).decode("utf-8", "ignore")
    hits = sorted(set(re.findall(r'https?://[^"\'\s<>]+\.zip', text)))
    hits = [h for h in hits if re.search(pattern, h, re.I)]
    if not hits:
        raise SystemExit(f"could not find the icon package link on {page}; download it by hand and set the env var")
    return hits[-1]


def package(provider, refresh=False):
    """Path of the cached official ZIP for aws / gcp / azure."""
    env = os.environ.get(f"{provider.upper()}_ICONS_ZIP")
    if env and pathlib.Path(env).is_file():
        return pathlib.Path(env)

    def produce():
        url = env or {"aws": lambda: discover_zip(AWS_PAGE, r"Icon-package|Asset-Package"),
                      "gcp": lambda: GCP_ZIP,
                      "azure": lambda: discover_zip(AZURE_PAGE, r"Azure_Public_Service_Icons")}[provider]()
        print(f"downloading {provider} icon package: {url}", file=sys.stderr)
        (CACHE / f"{provider}.url").write_text(url)
        return fetch(url, 300)

    return cached(f"{provider}.zip", produce, refresh)


def package_url(provider):
    p = CACHE / f"{provider}.url"
    return p.read_text().strip() if p.exists() else os.environ.get(f"{provider.upper()}_ICONS_ZIP", provider)


_si = {}


def simple_icons(refresh=False):
    if "data" not in _si:
        ver = json.loads(fetch("https://data.jsdelivr.com/v1/packages/npm/simple-icons/resolved", 30))["version"]
        p = cached(f"simple-icons-{ver}.json", lambda: fetch(SI_CDN.format(v=ver) + "data/simple-icons.json"), refresh)
        data = json.loads(p.read_text())
        _si.update(version=ver, data=data, by_slug={(d.get("slug") or slugify_si(d["title"])): d for d in data})
    return _si


def slugify_si(title):
    s = title.lower().replace("+", "plus").replace(".", "dot").replace("&", "and")
    return re.sub(r"[^a-z0-9]", "", s)


# ───────────────────────────── package indexes ─────────────────────────────
def zip_svgs(provider):
    z = zipfile.ZipFile(package(provider))
    return z, [n for n in z.namelist() if n.lower().endswith(".svg") and "__MACOSX" not in n and "/._" not in n]


def words(s):
    s = re.sub(r"^(Arch|Res)_", "", pathlib.PurePath(s).stem)
    s = re.sub(r"_(16|32|48|64)(_(Light|Dark))?$", "", s)
    s = re.sub(r"^\d+-icon-service-", "", s)
    return re.sub(r"[_\-]+", " ", s).strip()


STOP = {"and", "for", "of", "the", "a", "an", "aws", "amazon", "azure", "google", "cloud"}


def tokens(q):
    """Query words, with abbreviations expanded word by word ("sqs queue" -> simple queue service queue)."""
    q = q.lower().strip()
    q = ALIASES.get(q, q)
    out = []
    for t in re.split(r"[\s_\-/]+", q):
        out += ALIASES.get(t, t).split() if t in ALIASES else [t]
    toks = [t for t in out if t and t not in STOP]
    return toks or [t for t in out if t]


def score(name, toks):
    """All words found: full score. At least half found: a lower score, so a near miss still shows up."""
    n = words(name).lower()
    hit = [t for t in toks if t in n]
    if not toks or not hit or (len(hit) < len(toks) and 2 * len(hit) < len(toks)):
        return 0
    s = (10 if len(hit) == len(toks) else 2) + 5 * sum(1 for t in hit if re.search(rf"\b{re.escape(t)}\b", n))
    return s - len(n) / 40


def aws_pick(names, kind, stem):
    """Exact file for 'arch:Amazon-EKS' / 'res:Users' / 'group:Region' ids."""
    pats = {"arch": [rf"/Arch_{re.escape(stem)}_64\.svg$", rf"/Arch_{re.escape(stem)}_48\.svg$"],
            "res": [rf"/Res_{re.escape(stem)}_48_Light\.svg$", rf"/Res_{re.escape(stem)}_48\.svg$"],
            "group": [rf"/{re.escape(stem)}_32\.svg$"]}[kind]
    for pat in pats:
        hit = [n for n in names if re.search(pat, n)]
        if hit:
            return hit[0]
    return None


def aws_candidates(names, query):
    """Rank AWS files; keep one size per icon (Arch 64, Res 48 Light, Group 32 light)."""
    keep = [n for n in names if re.search(r"/Arch_.*_64\.svg$", n) or re.search(r"/Res_.*_48(_Light)?\.svg$", n)
            or (n.startswith("Architecture-Group") and not n.endswith("_Dark.svg"))]
    seen, out = set(), []
    for n in sorted(keep, key=lambda n: -score(n, tokens(query))):
        if score(n, tokens(query)) <= 0:
            break
        kind = "arch" if "/Arch_" in n else "res" if "/Res_" in n else "group"
        stem = re.sub(r"^(Arch|Res)_|_(32|48|64)(_Light)?\.svg$", "", pathlib.PurePath(n).name)
        if (kind, stem) in seen:
            continue
        seen.add((kind, stem))
        out.append((f"{kind}:{stem}", n))
    return out


def gcp_candidates(names, query):
    folders = sorted({n.split("/")[0] for n in names if "/" in n})
    ranked = sorted(folders, key=lambda f: -score(f, tokens(query)))
    return [(f, f"{f}/{f}.svg") for f in ranked if score(f, tokens(query)) > 0]


def azure_candidates(names, query):
    ranked = sorted(names, key=lambda n: -score(n, tokens(query)))
    out = []
    for n in ranked:
        if score(n, tokens(query)) <= 0:
            break
        out.append((words(n).replace(" ", "-"), n))
    return out


def azure_pick(names, ident):
    want = ident.lower()
    hit = [n for n in names if words(n).replace(" ", "-").lower() == want]
    return hit[0] if hit else None


# ───────────────────────────── svg hygiene ─────────────────────────────
def clean_svg(svg):
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg, flags=re.I)
    svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.S)
    svg = re.sub(r"<(script|foreignObject)\b.*?</\1>", "", svg, flags=re.S | re.I)
    svg = re.sub(r"\son[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg, flags=re.I)
    svg = re.sub(r"<title>.*?</title>\s*", "", svg, flags=re.S)
    return svg.strip() + "\n"


def set_root_fill(svg, color):
    svg = re.sub(r'(<svg\b[^>]*?)\sfill="[^"]*"', r"\1", svg, count=1)
    return re.sub(r"<svg\b", f'<svg fill="{color}"', svg, count=1)


def normalize_size(svg):
    """Iconify returns width="1.2em": replace with viewBox units so <image> sizing is predictable."""
    m = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg)
    if m:
        svg = re.sub(r'(<svg\b[^>]*?)\swidth="[^"]*"', r"\1", svg, count=1)
        svg = re.sub(r'(<svg\b[^>]*?)\sheight="[^"]*"', r"\1", svg, count=1)
        svg = re.sub(r"<svg\b", f'<svg width="{m[1]}" height="{m[2]}"', svg, count=1)
    return svg


# ───────────────────────────── commands ─────────────────────────────
def record(dest, name, provider, origin, terms):
    src = dest / "SOURCES.md"
    if not src.exists():
        src.write_text("# Icon sources\n\nIcons are trademarks of their owners, used only to refer to each technology in\n"
                       "architecture diagrams. Written by `icons.py`; one row per file.\n\n"
                       "| File | Provider | Origin | Terms | Date |\n| --- | --- | --- | --- | --- |\n")
    lines = [l for l in src.read_text().splitlines() if not l.startswith(f"| {name}.svg |")]
    lines.append(f"| {name}.svg | {provider} | {origin} | {terms} | {datetime.date.today().isoformat()} |")
    src.write_text("\n".join(lines) + "\n")


def default_name(provider, ident):
    if provider == "aws":
        kind, _, stem = ident.partition(":")
        s = re.sub(r"^(Amazon|AWS)-", "", stem)
        s = re.sub(r"[_\s]+", "-", s).lower()
        return {"group": f"group-{s}", "res": f"aws-res-{s}"}.get(kind, f"aws-{s}")
    if provider == "gcp":
        return "gcp-" + ident.replace("_", "-")
    if provider == "azure":
        return "azure-" + ident.lower()
    if provider == "brand":
        return "brand-" + ident
    prefix, _, icon = ident.partition(":")
    return ("brand-" if prefix == "logos" else "gen-") + icon


def get_svg(provider, ident, color=None):
    """Return (svg_text, origin, terms) for an exact id; raise LookupError with suggestions otherwise."""
    if provider in ("aws", "gcp", "azure"):
        z, names = zip_svgs(provider)
        if provider == "aws":
            kind, _, stem = ident.partition(":")
            path = aws_pick(names, kind, stem) if stem else None
            cands = aws_candidates(names, ident) if not path else []
        elif provider == "gcp":
            path = f"{ident}/{ident}.svg" if f"{ident}/{ident}.svg" in names else None
            cands = gcp_candidates(names, ident) if not path else []
        else:
            path = azure_pick(names, ident)
            cands = azure_candidates(names, ident) if not path else []
        if not path:
            if len(cands) >= 1 and (len(cands) == 1 or score(cands[0][1], tokens(ident)) > score(cands[1][1], tokens(ident)) + 4):
                ident, path = cands[0]
                print(f"  matched '{ident}'", file=sys.stderr)
            else:
                raise LookupError(f"no exact {provider} icon '{ident}'. Candidates:\n" +
                                  "\n".join(f"    {i}" for i, _ in cands[:12]) if cands else
                                  f"no {provider} icon matches '{ident}'")
        svg = z.read(path).decode("utf-8")
        if color:
            svg = set_root_fill(svg, color)
        return clean_svg(svg), f"{package_url(provider).rsplit('/', 1)[-1]} › {path}", TERMS[provider], ident
    if provider == "brand":
        si = simple_icons()
        d = si["by_slug"].get(ident)
        if not d:
            near = [s for s in si["by_slug"] if all(t in s for t in tokens(ident))][:12]
            raise LookupError(f"no Simple Icons slug '{ident}'. Try: {', '.join(near) or 'icons.py search ' + ident}")
        url = SI_CDN.format(v=si["version"]) + f"icons/{ident}.svg"
        svg = set_root_fill(fetch(url, 30).decode("utf-8"), color or f"#{d['hex']}")
        return clean_svg(svg), url, TERMS["brand"] + (f"; guidelines {d['guidelines']}" if d.get("guidelines") else ""), ident
    if provider == "iconify":
        if ":" not in ident:
            raise LookupError("iconify ids look like logos:kubernetes or lucide:server")
        prefix, name = ident.split(":", 1)
        q = f"?color={urllib.parse.quote(color)}" if color else ""
        url = f"{ICONIFY}/{prefix}/{name}.svg{q}"
        svg = fetch(url, 30).decode("utf-8")
        if not svg.lstrip().startswith("<svg"):
            raise LookupError(f"iconify has no icon {ident}")
        lic = json.loads(fetch(f"{ICONIFY}/collections?prefixes={prefix}", 30)).get(prefix, {}).get("license", {})
        return clean_svg(normalize_size(svg)), url, f"Iconify {prefix} ({lic.get('spdx') or lic.get('title') or 'see collection'})", ident
    raise LookupError(f"unknown provider {provider}")


def cmd_add(a):
    dest = pathlib.Path(a.dir)
    dest.mkdir(parents=True, exist_ok=True)
    try:
        svg, origin, terms, ident = get_svg(a.provider, a.ident, a.color)
    except LookupError as e:
        sys.exit(str(e))
    name = a.name or default_name(a.provider, ident)
    (dest / f"{name}.svg").write_text(svg, encoding="utf-8")
    record(dest, name, a.provider, origin, terms)
    print(f"{dest / (name + '.svg')}")


def cmd_preset(a):
    dest = pathlib.Path(a.dir)
    dest.mkdir(parents=True, exist_ok=True)
    names = a.preset.split(",")
    failed = []
    for p in names:
        if p not in PRESETS:
            sys.exit(f"unknown preset {p}; choose from {', '.join(PRESETS)}")
        for name, (prov, ident) in PRESETS[p].items():
            if (dest / f"{name}.svg").exists() and not a.force:
                continue
            try:
                svg, origin, terms, _ = get_svg(prov, ident)
            except (LookupError, OSError) as e:
                failed.append(f"{name}: {str(e).splitlines()[0]}")
                continue
            (dest / f"{name}.svg").write_text(svg, encoding="utf-8")
            record(dest, name, prov, origin, terms)
            print(f"  {name}")
    print(f"{dest}: {len(list(dest.glob('*.svg')))} icons")
    if failed:
        print("not found (check the id with `icons.py search`):\n  " + "\n  ".join(failed), file=sys.stderr)


def cmd_search(a):
    q = a.query
    provs = ["aws", "gcp", "azure", "brand", "iconify"] if a.provider == "all" else [a.provider]
    for prov in provs:
        try:
            if prov in ("aws", "gcp", "azure"):
                _, names = zip_svgs(prov)
                cands = {"aws": aws_candidates, "gcp": gcp_candidates, "azure": azure_candidates}[prov](names, q)
                rows = [i for i, _ in cands[: a.limit]]
            elif prov == "brand":
                si = simple_icons()
                toks = [t for t in re.split(r"[\s_\-/]+", q.lower()) if t]
                rows = [f"{s}  ({d['title']}, #{d['hex']})" for s, d in si["by_slug"].items()
                        if all(t in (s + " " + d["title"].lower()) for t in toks)][: a.limit]
            else:
                res = json.loads(fetch(f"{ICONIFY}/search?query={urllib.parse.quote(q)}&limit={max(a.limit, 32)}"
                                       f"&prefixes=logos,lucide,tabler,mdi", 30))
                rows = res.get("icons", [])[: a.limit]
        except (OSError, SystemExit) as e:
            rows = [f"(unavailable: {e})"]
        if rows:
            print(f"[{prov}]  icons.py add {prov} <id>")
            for r in rows:
                print("   ", r)


def cmd_list(a):
    here = pathlib.Path(__file__).resolve().parent.parent / "assets" / "icons"
    for d in (pathlib.Path(a.dir), here):
        if d.is_dir():
            files = sorted(p.stem for p in d.glob("*.svg")) + sorted(p.name for p in d.glob("*.png"))
            print(f"{d} ({len(files)})")
            for i in range(0, len(files), 4):
                print("   " + "  ".join(f"{f:<32}" for f in files[i:i + 4]).rstrip())


def cmd_prune(a):
    """Delete icons of --dir that none of the given rendered SVGs embed, and their SOURCES.md rows."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from archdiagram import icon_data_uri
    d = pathlib.Path(a.dir)
    pages = [pathlib.Path(x).read_text(encoding="utf-8") for x in a.svgs]
    gone = []
    for f in sorted(list(d.glob("*.svg")) + list(d.glob("*.png"))):
        uri = icon_data_uri(f)
        if not any(uri in page for page in pages):
            gone.append(f)
    kept = len(list(d.glob("*.svg")) + list(d.glob("*.png"))) - len(gone)
    print(f"{len(gone)} unused, {kept} used" + ("" if a.yes else "  (dry run: add --yes to delete)"))
    for f in gone:
        print("   ", f.name)
    if a.yes and gone:
        for f in gone:
            f.unlink()
        src = d / "SOURCES.md"
        if src.exists():
            names = {f.name for f in gone}
            lines = [l for l in src.read_text().splitlines()
                     if not (l.startswith("| ") and l.split(" | ")[0][2:] in names)]
            src.write_text("\n".join(lines) + "\n")


def cmd_refresh(a):
    for prov in ("aws", "gcp", "azure"):
        try:
            print(prov, package(prov, refresh=True))
        except Exception as e:  # noqa: BLE001 - report and continue with the others
            print(prov, "failed:", e, file=sys.stderr)
    simple_icons(refresh=True)
    print("simple-icons", _si["version"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--provider", default="all", choices=["aws", "gcp", "azure", "brand", "iconify", "all"])
    s.add_argument("--limit", type=int, default=10)
    s.set_defaults(fn=cmd_search)
    s = sub.add_parser("add")
    s.add_argument("provider", choices=["aws", "gcp", "azure", "brand", "iconify"])
    s.add_argument("ident")
    s.add_argument("--as", dest="name")
    s.add_argument("--dir", default="icons")
    s.add_argument("--color", help="fill color, e.g. '#242F3E' (brand: override official hex; iconify: monochrome sets)")
    s.set_defaults(fn=cmd_add)
    s = sub.add_parser("preset")
    s.add_argument("preset", help=", ".join(PRESETS) + " (comma-separated for several)")
    s.add_argument("--dir", default="icons")
    s.add_argument("--force", action="store_true", help="overwrite existing files")
    s.set_defaults(fn=cmd_preset)
    s = sub.add_parser("list")
    s.add_argument("--dir", default="icons")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("prune", help="delete icons the rendered diagrams do not use")
    s.add_argument("svgs", nargs="+", help="every rendered page .svg that uses this icons folder")
    s.add_argument("--dir", default="icons")
    s.add_argument("--yes", action="store_true", help="delete (default: only list)")
    s.set_defaults(fn=cmd_prune)
    s = sub.add_parser("refresh")
    s.set_defaults(fn=cmd_refresh)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
