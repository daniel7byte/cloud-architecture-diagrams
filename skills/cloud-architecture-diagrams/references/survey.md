# Surveying a repository

Goal: a list of nodes, groups and edges where every item points to a file. Run the commands from the repository
root and read the files they find. If the infrastructure is not in the repository, ask for it or for access.

## Find the infrastructure

```bash
git ls-files | grep -Ei '\.(tf|tfvars|bicep|hcl)$|cdk\.json|sst\.config|Pulumi\.|serverless\.ya?ml|template\.ya?ml|cloudformation|docker-compose|Chart\.yaml|kustomization|values.*\.ya?ml|k8s/|helm/|\.github/workflows|\.gitlab-ci|azure-pipelines|cloudbuild|Dockerfile'
```

## Per stack: what to grep

| Stack | Command | Gives |
| --- | --- | --- |
| Terraform | `grep -rhoE '^\s*resource "[a-z0-9_]+"' --include=*.tf . \| sort \| uniq -c \| sort -rn` | resource types and counts |
| Terraform modules | `grep -rn 'source *=' --include=*.tf .` | registry modules (vpc, eks, rds...) hide many resources |
| AWS CDK | `grep -rnoE 'new [a-z0-9_]+\.[A-Z][A-Za-z]+\(' --include=*.ts --include=*.py lib/ bin/ infra/` | constructs |
| SST / Pulumi | `grep -rnoE 'new (sst|aws|gcp|azure)[.a-zA-Z]*\(' --include=*.ts .` | components |
| CloudFormation / SAM | `grep -rnE 'Type: *(AWS|Custom)::' --include=*.y*ml .` | resource types |
| Serverless Framework | `sed -n '/^functions:/,/^[a-z]/p' serverless.yml` | functions and events |
| Bicep / ARM | `grep -rnE "^resource " --include=*.bicep .` | Azure resources |
| Kubernetes / Helm | `grep -rhE '^kind:' --include=*.yaml --include=*.yml . \| sort \| uniq -c` | workloads, ingress, jobs |
| Compose | `sed -n '/^services:/,$p' docker-compose.yml` | containers and dependencies |
| CI/CD | `grep -rnE 'on:|branches|environment:|aws-actions|google-github-actions|azure/login|role-to-assume' .github/workflows` | triggers, environments, OIDC |
| Regions | `grep -rnoE '(us|eu|ap|sa|ca|me|af)-[a-z]+-[0-9]|[a-z]+-[a-z]+[0-9]|eastus2?|westeurope' --include=*.tf --include=*.ts --include=*.y*ml . \| sort -u` | where things run |
| External services | `grep -rnoE 'https://[a-z0-9.-]+\.(com|io|net|co)' src/ packages/ app/ \| sort -u` and SDK imports (`stripe`, `@google-cloud`, `googleapis`, `@azure`, `openai`, `@anthropic-ai`, `twilio`, `sendgrid`, `pusher`) | third parties |

## Rules

- A commented-out resource, a disabled feature flag or a resource behind a `count = 0` is not drawn; mention it in
  the notes if it matters.
- Things managed outside IaC (a database created by hand, a DNS registrar) come from the README or the user. Say
  so in a sublabel ("managed outside Terraform").
- Repeated resources (N queues, N functions) are drawn as one group with a count, not N icons.
- Keep the evidence: put the source paths in the footer (`Source: infra/*.tf, .github/workflows/deploy.yml`).
