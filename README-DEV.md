# 🛠️ IPXA Developer Guide

Internal architecture, local development, load testing, RPM/DEB packaging, documentation builds, and the CI/CD release process.

For the product overview and quick deployment, see [README.md](README.md).

---

## 📂 Repository Structure

```text
ipxa/
├── api/                      # Flask REST API, Gunicorn config, and feed sync engine
│   ├── controllers/          # HTTP blueprints (auth, IP lookup, feeds, config/stats)
│   ├── middleware/           # Auth decorators, JWT/API-key validation, utilities
│   ├── repository/           # SQLite persistence and PyTricia radix tree indexes
│   ├── tools/                # Feed downloaders, GeoIP parsers, scheduled jobs
│   ├── gunicorn_config.py    # Gunicorn worker/thread and lifecycle configuration
│   ├── routes.py             # Blueprint registration
│   └── tasks.py              # Background feed synchronization tasks
├── config/                   # Pre-configured JSON catalogs (RBL, bypass, GeoIP/ASN)
├── hooks/                    # Native edge server Lua integrations
│   ├── httpd/                # Apache mod_lua hook & Dockerfile
│   └── openresty/            # OpenResty / Nginx Lua hook & Dockerfile
├── packaging/                # Native Linux packaging
│   ├── rpm/                  # RPM spec and helper files (EL8 / EL9 / EL10)
│   ├── deb/                  # DEB build script and metadata (Ubuntu 22 / 24 / 26)
│   ├── Dockerfile.rpm        # Containerized RPM builder
│   └── Dockerfile.deb        # Containerized DEB builder
├── tests/                    # Locust load test suite and SVG chart generator
├── web/                      # Angular 22 Admin Dashboard (Material M3, ngx-translate)
│   ├── app/                  # Standalone components, services, models, interceptors
│   └── assets/i18n/          # Translations (en_US.json, pt_BR.json)
├── .github/
│   ├── pages/                # VitePress documentation site (GitHub Pages)
│   ├── workflows/            # CI/CD pipelines
│   └── dependabot.yml        # Automated dependency updates
├── Dockerfile                # Multi-stage runtime image (frontend + Python backend)
├── docker-compose.yml        # Local development stack with live-mounted sources
├── api.rest                  # Ready-to-run REST Client requests
├── cli.py                    # CLI entrypoints
├── config.py                 # Environment and runtime configuration
└── main.py                   # Application bootstrap
```

### Architectural Boundaries

- **Backend (`api/`)**: Controllers handle HTTP validation and auth; `repository/` owns SQLite and in-memory `PyTricia` radix lookups; `tools/` and `tasks.py` handle remote feed ingestion and GeoIP parsing.
- **Frontend (`web/`)**: Angular 22 standalone components with Angular Material. Keep `web/assets/i18n/en_US.json` and `pt_BR.json` strictly synchronized whenever labels change.
- **Documentation (`.github/pages/`)**: VitePress static site with `en-US` (root) and `pt-BR` (`/pt/`) locales.

---

## 💻 Local Development

### 1. Local Stack (`docker-compose.yml`)

`docker-compose.yml` builds the image and mounts `api/`, `config/`, `hooks/`, `config.py`, and `main.py` for fast iteration:

```bash
docker compose up -d --build
```

| Endpoint | Purpose | Default Credentials |
| :--- | :--- | :--- |
| `http://localhost:5000/ipxa` | Admin Dashboard | `admin@local` / `admin` |
| `http://localhost:5000/ipxa/api/ip/quick/14.152.94.1` | Quick IP lookup | Header `x-api-key: dev_api_key` |

### 2. Frontend (`web/`)

Requires Node.js 22+:

```bash
cd web
npm install --legacy-peer-deps
npm run build     # production build
npm start         # development server with live reload
```

### 3. Documentation Site (`.github/pages/`)

Built with **VitePress** (Node.js 22+):

```bash
cd .github/pages
npm ci
npm run dev       # local preview at http://127.0.0.1:5173/ipxa/
npm run build     # production static build -> .github/pages/dist
```

### 4. Backend Linting & Manual API Testing

Requires Python 3.12+:

```bash
pip install flake8 -r requirements.txt
flake8 . --exclude=web --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 . --exclude=web --count --exit-zero --max-complexity=50 --max-line-length=256 --statistics
```

Use [`api.rest`](api.rest) with the VS Code **REST Client** extension to exercise all authentication, IP lookup, feed management, and stats endpoints interactively.

---

## 🧪 Load Testing & Benchmarks (`locust`)

Running [`tests/locustfile.py`](tests/locustfile.py) against a local IPXA instance (`http://localhost:5000`) measures sustained throughput and latency under concurrent load (set `IPXA_UPDATE_PERF_ASSETS=false` to skip automatic asset regeneration):

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run load test (100 concurrent users for 30s across 2 worker processes)
locust -f tests/locustfile.py --headless --processes 2 -u 100 -r 50 -t 30s
```

---

## 📦 Building Packages Locally

### Docker Runtime Image

```bash
docker buildx build --target main -t liberatti/ipxa:dev .
```

### RPM Packages (EL8, EL9, and EL10)

Using [`packaging/Dockerfile.rpm`](packaging/Dockerfile.rpm) and [`packaging/rpm/ipxa.spec`](packaging/rpm/ipxa.spec):

```bash
# Set EL_VERSION to 8, 9, or 10
EL_VERSION=10
docker build -f packaging/Dockerfile.rpm \
  --build-arg EL_IMAGE=almalinux:$EL_VERSION \
  --build-arg RPM_DIST=.el$EL_VERSION \
  --build-arg RPM_VERSION=1.0.13 \
  --build-arg RPM_RELEASE=1 \
  -t ipxa-rpm:el$EL_VERSION .
docker run --rm -v "$PWD/dist/rpms/el$EL_VERSION:/out" ipxa-rpm:el$EL_VERSION
```

### DEB Packages (Ubuntu 22.04, 24.04, and 26.04)

Using [`packaging/Dockerfile.deb`](packaging/Dockerfile.deb) and [`packaging/deb/build-deb.sh`](packaging/deb/build-deb.sh):

```bash
# Set UBUNTU_VER to 22.04, 24.04, or 26.04
UBUNTU_VER=24.04
docker build -f packaging/Dockerfile.deb \
  --build-arg UBUNTU_IMAGE=ubuntu:$UBUNTU_VER \
  --build-arg UBUNTU_TAG=ubuntu$UBUNTU_VER \
  --build-arg DEB_VERSION=1.0.13 \
  --build-arg DEB_RELEASE=1 \
  -t ipxa-deb:ubuntu$UBUNTU_VER .
docker run --rm -v "$PWD/dist/debs/ubuntu$UBUNTU_VER:/out" ipxa-deb:ubuntu$UBUNTU_VER
```

---

## 🔌 Feed Catalog Schema (`config/`)

Feeds are defined as JSON files in `config/` and can also be edited dynamically from the Admin Dashboard:

| Field | Description |
| :--- | :--- |
| `name` | Human-friendly identifier for the feed |
| `slug` | Unique internal identifier |
| `type` | `reputation` (threat scoring), `bypass` (allowlisting), or `geoip` |
| `format` | `cdir_text` (plain text URL), `cdir_gz` (compressed URL), or `embedded` (manual CIDR list) |
| `source` | Public download URL (when format is remote) |
| `data` | Array of CIDRs / IPs (when format is `embedded`) |
| `risk_score` | Weighted score contribution (`0`–`10`) |
| `update_interval` | Automatic synchronization interval (`hourly`, `daily`) |
| `credentials` | Optional provider credentials (`token` for `ipinfo`, `username`/`password` for `iblocklist`, `account_id`/`license_key` for `maxmind`) |

---

## 🔄 Release & CI/CD Workflow

GitHub Actions workflows in `.github/workflows/` automate validation, packaging, documentation, and releases:

```mermaid
flowchart LR
    A["Push to v1.0.x-rc / v*-fix"] --> B["CI / develop"]
    B --> C["Docker Hub: v1.0.x-rc"]
    B --> K["RPM (EL8-10) & DEB (Ubuntu 22-26)"]
    C --> D["Pull Request to main"]
    D --> M["CI / main checks"]
    M --> E["PR Merged"]
    E --> F["CI / main"]
    F --> G["Docker Hub: v1.0.x & latest"]
    F --> H["Git Tag & Release + Packages"]
    F --> I["Delete source branch & Close Milestone"]
```

### Release Candidates & Hotfixes (`develop-flow.yml`)

Runs on `push` or `pull_request` for `v*-rc` and `v*-fix` branches:

- **Lint:** `flake8` on Python 3.12.
- **Docker:** Multi-arch build (`linux/amd64`, `linux/arm64`). On `push`, publishes `liberatti/ipxa:<branch>` without touching `latest`.
- **Packages:** Builds RPMs (`el8`, `el9`, `el10`) and DEBs (`ubuntu22`, `ubuntu24`, `ubuntu26`) as workflow artifacts.

### Production Release (`release-flow.yml`)

Runs when a pull request from `vX.Y.Z-rc` or `vX.Y.Z-fix` is merged into `main`:

- **Version Resolution:** `vX.Y.Z-rc` → `vX.Y.Z`; `vX.Y.Z-fix` → `vX.Y.Z-hotfix-YYYYMMDDHHMMSS`.
- **Docker:** Publishes multi-arch manifests as `liberatti/ipxa:<version>` and `liberatti/ipxa:latest`.
- **GitHub Release:** Generates milestone-based release notes, creates the Git tag, attaches all `.rpm` and `.deb` packages, deletes the source branch, and closes the milestone.

### Supporting Workflows

- **`main-checks.yml`**: Runs `flake8` validation on pull requests targeting `main`.
- **`pages.yml`**: Builds the VitePress documentation from `.github/pages` and deploys it to GitHub Pages.
- **`cleanup-cache.yml`**: Runs every 6 hours to enforce a 512 MB cache budget, prune caches/artifacts older than 1 day, remove workflow runs older than 7 days, and keep the 3 latest releases.
- **`dependabot.yml`**: Weekly dependency update checks for `pip`, `npm` (`/web` and `/.github/pages`), `docker`, and `github-actions`.
