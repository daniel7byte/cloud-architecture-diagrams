# Icons and logos

`scripts/icons.py` downloads icons from official sources, caches the packages, cleans the SVGs and logs every file
in `<dir>/SOURCES.md`. Diagrams embed the SVG as a data URI, so outputs are self-contained.

## Sources

| Provider | Source | Notes |
| --- | --- | --- |
| `aws` | AWS Architecture Icons package, link discovered on https://aws.amazon.com/architecture/icons/ | ids `arch:<Stem>` (service, 64 px), `res:<Stem>` (resource, 48 px `_Light`), `group:<Stem>` (32 px) |
| `gcp` | https://cloud.google.com/icons (package `google-cloud-icons.zip`) | id = folder name (`cloud_run`, `google_kubernetes_engine`) |
| `azure` | Azure Public Service Icons, link discovered on https://learn.microsoft.com/azure/architecture/icons/ | id = file name without the numeric prefix (`Kubernetes-Services`) |
| `brand` | Simple Icons (CC0) via jsDelivr | id = slug; the official hex color is applied to the SVG |
| `iconify` | https://api.iconify.design | `logos:<name>` multicolor brand logos (CC0); `lucide:`, `tabler:`, `mdi:` generic pictograms (pass `--color "#242F3E"`) |

Packages are cached in `$XDG_CACHE_HOME/cloud-architecture-diagrams` (default `~/.cache/...`). `icons.py refresh`
re-downloads them. Without network, or when a page changes, download the ZIP by hand and point to it:
`AWS_ICONS_ZIP=/path/Icon-package.zip`, `GCP_ICONS_ZIP=...`, `AZURE_ICONS_ZIP=...` (a URL also works).

## Commands

```bash
icons.py search "<words or abbreviation>" [--provider aws|gcp|azure|brand|iconify|all]
icons.py add <provider> <id> [--as <name>] [--dir <icons dir>] [--color "#hex"]
icons.py preset <names, comma separated> [--dir <icons dir>] [--force]
icons.py list [--dir <icons dir>]
icons.py prune <page.svg> [<more.svg> ...] [--dir <icons dir>] [--yes]
```

`prune` compares each icon file with what the rendered pages embed and deletes the ones no page uses, along with
their `SOURCES.md` rows. Pass every page that shares the folder. Without `--yes` it only lists.

Search understands common abbreviations word by word (eks, ecs, ecr, s3, sqs, sns, alb, nlb, iam, kms, acm,
nat, igw, msk, oidc, gke, gcs, aks...), so `"sqs queue"`, `"s3 bucket"`, `"iam role"` or `"cloudwatch alarm"` find
the resource icons. When no id has every word, ids with at least half of them are listed further down. Search
with the service name plus the resource (`"dynamodb table"`), not with a sentence. `add` with a query instead of an exact id picks the best match when it is clearly ahead, and
lists the candidates otherwise.

## Presets

| Preset | Content |
| --- | --- |
| `aws-groups` | `group-aws-cloud`, `group-aws-account`, `group-region`, `group-vpc`, `group-public-subnet`, `group-private-subnet`, `group-auto-scaling`, `group-corporate-data-center`, `group-ec2-instance-contents` |
| `aws-core` | ~65 services and resources: `aws-users`, `aws-internet`, `aws-route53`, `aws-cloudfront`, `aws-waf`, `aws-alb`, `aws-nat-gateway`, `aws-internet-gateway`, `aws-ec2`, `aws-lambda`, `aws-ecs`, `aws-fargate`, `aws-eks`, `aws-ecr`, `aws-s3`, `aws-rds`, `aws-aurora-postgresql`, `aws-rds-proxy`, `aws-dynamodb`, `aws-elasticache`, `aws-sqs`, `aws-sns`, `aws-eventbridge`, `aws-step-functions`, `aws-iam`, `aws-kms`, `aws-secrets-manager`, `aws-cloudwatch`, `aws-cloudtrail`, `aws-bedrock`... |
| `gcp-core` | ~35: `gcp-gke`, `gcp-cloud-run`, `gcp-cloud-sql`, `gcp-bigquery`, `gcp-cloud-storage`, `gcp-pubsub`, `gcp-vpc`, `gcp-load-balancing`, `gcp-cloud-armor`, `gcp-project`... |
| `azure-core` | ~25: `azure-aks`, `azure-app-service`, `azure-functions`, `azure-sql-database`, `azure-cosmos-db`, `azure-postgresql`, `azure-vnet`, `azure-subnet`, `azure-application-gateway`, `azure-front-door`, `azure-key-vault`, `azure-subscription`, `azure-resource-group`... |
| `cloud-logos` | provider logos for containers: `logo-aws`, `logo-google-cloud`, `logo-azure`, `logo-kubernetes`, `logo-cloudflare`... |
| `devops-brands` | ~35 Simple Icons: `brand-github`, `brand-githubactions`, `brand-gitlab`, `brand-terraform`, `brand-kubernetes`, `brand-helm`, `brand-argo`, `brand-docker`, `brand-datadog`, `brand-grafana`, `brand-postgresql`, `brand-redis`, `brand-stripe`... |

Run `icons.py list --dir <dir>` for the exact names you have.

## Naming

Lowercase with hyphens, prefix by origin: `aws-`, `aws-res-`, `group-`, `gcp-`, `azure-`, `brand-` (monochrome
Simple Icons), `logo-` (multicolor provider logos), `gen-` (generic pictograms). Use `--as` for short names
(`aws-rds-proxy` instead of `aws-res-amazon-rds-proxy-instance`).

## Choosing between sources

1. A cloud service: the provider's official package. Never a third-party redraw.
2. A product or SaaS: Simple Icons (`brand`) when a single color reads well; Iconify `logos:` for the multicolor
   mark (Google, Microsoft products, provider logos).
3. Nothing official: a bundled `gen-*` pictogram, or Iconify `lucide:`/`tabler:` with `--color "#242F3E"`, and the
   product name as the label. Never draw a third-party mark by hand.

## Bundled pictograms

`assets/icons/gen-*.svg` (48 × 48, stroke `#242F3E`, MIT): api, bank, bot, building, clock, government, idp,
integration, key, mail, objects, person, phone, service, vault, web, worker.

## Trademarks

Logos are trademarks of their owners. Use them only to refer to the technology in architecture diagrams, never in
a way that suggests endorsement, and keep `SOURCES.md` next to the icons. AWS, Google Cloud and Azure publish
their icon sets for exactly this use; read the terms on the pages linked above before redistributing the files
themselves.
