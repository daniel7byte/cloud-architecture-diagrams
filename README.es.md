# cloud-architecture-diagrams

[![skills.sh](https://skills.sh/b/daniel7byte/cloud-architecture-diagrams)](https://skills.sh/daniel7byte/cloud-architecture-diagrams)

[Agent Skill](https://agentskills.io/) que dibuja diagramas de arquitectura de nube como código, con el estilo visual
de AWS Architecture Icons, para sistemas en **AWS, Google Cloud, Azure y multicloud**. Un script de Python por
diagrama genera cuatro archivos: **SVG** independiente, página **HTML** con zoom, **PNG** 2x y **draw.io** editable.

[English](README.md)

![Aplicación web en AWS en tres zonas de disponibilidad](examples/aws-web-app/output/aws-web-app.png)

## Qué hace

- **Primero lee el sistema real.** El agente revisa la IaC (Terraform, CDK, SST, Pulumi, CloudFormation, Bicep,
  Helm), los workflows de CI y el código, y solo dibuja lo que puede señalar en un archivo.
- **Íconos oficiales, descargados cuando se necesitan.** `icons.py` busca y descarga íconos de los paquetes
  oficiales de AWS, Google Cloud y Azure, de Simple Icons (con el color oficial de la marca) y de Iconify. Guarda
  los paquetes en caché y anota cada archivo en `SOURCES.md`.
- **Un sistema visual consistente.** Modo claro, colores oficiales de contenedores (nube › región › VPC › AZ ›
  subred), íconos de 32 a 48 px, flechas ortogonales con etiquetas con halo, tipografía IBM Plex, leyenda y
  flujos numerados.
- **Un linter de composición.** Antes de escribir los archivos reporta textos encimados, textos sobre íconos,
  líneas que cruzan etiquetas y elementos fuera del lienzo, para que el agente los corrija.
- **draw.io editable.** Contenedores, conectores y textos quedan como figuras nativas de diagrams.net (al mover
  una VPC se mueven sus subredes); los íconos quedan como imágenes incrustadas.

## Instalación

```bash
npx skills add daniel7byte/cloud-architecture-diagrams
```

Marketplace de plugins de Claude Code:

```text
/plugin marketplace add daniel7byte/cloud-architecture-diagrams
/plugin install cloud-architecture-diagrams@cloud-architecture-diagrams
```

Manual: copia `skills/cloud-architecture-diagrams/` en `~/.claude/skills/` (o en `.claude/skills/` del proyecto, o
en la carpeta de skills de tu agente).

Requisitos: Python 3.9+ (solo la biblioteca estándar), Chrome, Chromium o Edge para el PNG, y red la primera vez
que se descargan íconos.

## Uso

Pídele a tu agente cosas como:

- «Dibuja la arquitectura de nube de este repositorio.»
- «Haz el diagrama de despliegue de la VPC con las tres zonas de disponibilidad, en PNG y draw.io.»
- «Actualiza docs/architecture después de migrar de ECS a EKS.»
- «Diagrama el esquema de DR: AWS primaria y Google Cloud en espera.»

El agente escribe un script como `docs/architecture/diagram.py`, descarga los íconos en
`docs/architecture/icons/`, lo ejecuta, corrige lo que reporta el linter y revisa el PNG.

Los comandos y la API de Python están en el [README en inglés](README.md#use) y en
[`SKILL.md`](skills/cloud-architecture-diagrams/SKILL.md).

## Ejemplos

| | |
| --- | --- |
| [`aws-web-app`](skills/cloud-architecture-diagrams/assets/examples/aws-web-app.py) | CloudFront + WAF → ALB → ECS en Fargate → Aurora y ElastiCache en tres AZ, línea de tiempo de CI/CD y flujos numerados |
| [`multicloud`](skills/cloud-architecture-diagrams/assets/examples/multicloud.py) | la misma aplicación en AWS (activa), Google Cloud (warm standby) y Azure (cold standby) detrás de Cloudflare, con banda de GitOps |

![Una aplicación en tres nubes](examples/multicloud/output/multicloud.png)

Los scripts de los ejemplos están dentro de la skill (`assets/examples/`), así que cada instalación los trae como
modelo. Sus salidas están en `examples/<nombre>/output/`.

## Marcas

AWS, Google Cloud, Azure y los logos de cada producto son marcas de sus dueños. La skill los usa solo para referirse
a cada tecnología en diagramas de arquitectura y no incluye ningún set de íconos de proveedores: los descarga de
sus fuentes oficiales cuando hacen falta. `examples/icons/` guarda los íconos que usan los ejemplos, con su origen
en `SOURCES.md`.

## Licencia

[MIT](LICENSE)
