# IPXA — Developer Guide

Guide for local development, running load tests (`locust`), linting, and building packages (`.rpm` and `.deb`).

---

## 🧪 Testing & Development Workflow

### 1. Load Testing & Updating Performance Assets (`locust`)

Running [`tests/locustfile.py`](tests/locustfile.py) against a local IPXA instance (`http://localhost:5000`) automatically regenerates [`.github/pages/src/assets/performance-chart.svg`](.github/pages/src/assets/performance-chart.svg) (used in `README.md`) and updates the Response Capacity metric card in `.github/pages` on completion (set `IPXA_UPDATE_PERF_ASSETS=false` to skip asset updates).

```bash
# 1. Install dev dependencies
pip install -r requirements-dev.txt

# 2. Run load test (100 concurrent users for 30s across 2 worker processes; auto-updates performance assets)
locust -f tests/locustfile.py --headless --processes 2 -u 100 -r 50 -t 30s

# 3. Verify GitHub Pages Angular build
cd .github/pages && npm install --legacy-peer-deps && npm run build -- --base-href /ipxa/
```

### 2. Python Lint & Frontend Build

```bash
# Python lint
flake8 . --exclude=web --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 . --exclude=web --count --exit-zero --max-complexity=50 --max-line-length=256 --statistics

# Angular production build
cd web && npm install --legacy-peer-deps && npm run build
```

### 3. Manual API Testing (`api.rest`)

The [`api.rest`](api.rest) file contains all API endpoints ready to run directly in VS Code / IDEs using the **REST Client** extension.

---

## 📦 Building Packages Locally

### RPM Packages (EL8, EL9, and EL10)

Using [`packaging/Dockerfile.rpm`](packaging/Dockerfile.rpm) and [`packaging/rpm/ipxa.spec`](packaging/rpm/ipxa.spec):

```bash
# EL8 (AlmaLinux / Rocky / RHEL 8)
docker build -f packaging/Dockerfile.rpm \
  --build-arg EL_IMAGE=almalinux:8 \
  --build-arg RPM_DIST=.el8 \
  -t ipxa-rpm:el8 .
docker run --rm -v "$PWD/dist/rpms/el8:/out" ipxa-rpm:el8

# EL9 (AlmaLinux / Rocky / RHEL 9)
docker build -f packaging/Dockerfile.rpm \
  --build-arg EL_IMAGE=almalinux:9 \
  --build-arg RPM_DIST=.el9 \
  -t ipxa-rpm:el9 .
docker run --rm -v "$PWD/dist/rpms/el9:/out" ipxa-rpm:el9

# EL10 (AlmaLinux / Rocky / RHEL 10)
docker build -f packaging/Dockerfile.rpm \
  --build-arg EL_IMAGE=almalinux:10 \
  --build-arg RPM_DIST=.el10 \
  -t ipxa-rpm:el10 .
docker run --rm -v "$PWD/dist/rpms/el10:/out" ipxa-rpm:el10
```

To customize version and release:

```bash
docker build -f packaging/Dockerfile.rpm \
  --build-arg RPM_VERSION=1.0.12 \
  --build-arg RPM_RELEASE=1 \
  -t ipxa-rpm:el9 .
```

### DEB Packages (Ubuntu 22.04, 24.04, and 26.04)

Using [`packaging/Dockerfile.deb`](packaging/Dockerfile.deb) and [`packaging/deb/build-deb.sh`](packaging/deb/build-deb.sh):

```bash
# Ubuntu 22.04 (Jammy)
docker build -f packaging/Dockerfile.deb \
  --build-arg UBUNTU_IMAGE=ubuntu:22.04 \
  --build-arg UBUNTU_TAG=ubuntu22.04 \
  -t ipxa-deb:ubuntu22 .
docker run --rm -v "$PWD/dist/debs/ubuntu22:/out" ipxa-deb:ubuntu22

# Ubuntu 24.04 (Noble)
docker build -f packaging/Dockerfile.deb \
  --build-arg UBUNTU_IMAGE=ubuntu:24.04 \
  --build-arg UBUNTU_TAG=ubuntu24.04 \
  -t ipxa-deb:ubuntu24 .
docker run --rm -v "$PWD/dist/debs/ubuntu24:/out" ipxa-deb:ubuntu24

# Ubuntu 26.04 (Resolute)
docker build -f packaging/Dockerfile.deb \
  --build-arg UBUNTU_IMAGE=ubuntu:26.04 \
  --build-arg UBUNTU_TAG=ubuntu26.04 \
  -t ipxa-deb:ubuntu26 .
docker run --rm -v "$PWD/dist/debs/ubuntu26:/out" ipxa-deb:ubuntu26
```

To customize version and release:

```bash
docker build -f packaging/Dockerfile.deb \
  --build-arg DEB_VERSION=1.0.12 \
  --build-arg DEB_RELEASE=1 \
  -t ipxa-deb:ubuntu24 .
```

---

## 🔌 RBL Feed Management

Feeds can be configured via JSON files in `config/` or dynamically edited in the Admin Dashboard:

| Field | Description |
| :--- | :--- |
| `name` | Human-friendly identifier for the feed |
| `slug` | Unique internal identifier |
| `type` | `reputation` (threat scoring) or `bypass` (allowlisting) |
| `format` | `cdir_text` (plain text URL), `cdir_gz` (compressed URL), or `embedded` (manual CIDR list) |
| `source` | Public download URL (when format is remote) |
| `data` | Array of CIDRs / IPs (when format is `embedded`) |
| `risk_score` | Weighted score contribution (0-10) |
| `update_interval` | Automatic synchronization interval (`hourly`, `daily`) |
| `credentials` | Optional provider credentials (`token` for `ipinfo`, `username`/`password` for `iblocklist`, `account_id`/`license_key` for `maxmind`) configured via the Admin Dashboard |

---

## 🔄 Release & CI/CD Workflow

IPXA follows an automated release lifecycle managed by GitHub Actions workflows:

```mermaid
flowchart LR
    A["Push to v1.0.x-rc"] --> B["CI / develop"]
    B --> C["Docker Hub: liberatti/ipxa:v1.0.x-rc"]
    C --> D["Pull Request to main"]
    D --> E["PR Merged"]
    E --> F["CI / main"]
    F --> G["Docker Hub: v1.0.x & latest"]
    F --> H["Git Tag: v1.0.x"]
    F --> I["Delete v1.0.x-rc branch"]
    F --> J["GitHub Release & Close Milestone"]
```

### 1. Push to Release Candidate Branch (`v1.0.x-rc` / `v*-fix`)

When committing and pushing to a release candidate branch (e.g., `v1.0.11-rc` or `v*-fix`):
- **Code Check & Lint**: Runs code quality checks (`flake8`) and security validation.
- **Multi-Architecture Build**: Builds Docker images across `linux/amd64` and `linux/arm64`.
- **Pre-Release Docker Image**: Generates and pushes the multi-arch manifest to Docker Hub tagged with the branch name:
  ```bash
  docker pull liberatti/ipxa:v1.0.x-rc
  ```
- **Production Safety**: The `latest` tag is **not** modified during candidate branch builds.

### 2. Merge Pull Request to `main`

When a Pull Request from a `v1.0.x-rc` (or `v*-fix`) branch is merged into `main`:
- **Version Resolution**: Automatically extracts the release version from the source branch (e.g., `v1.0.11-rc` &rarr; `v1.0.11`).
- **Production Docker Images**: Builds and pushes the multi-arch image to Docker Hub under two tags:
  * `liberatti/ipxa:v1.0.x` (e.g., `liberatti/ipxa:v1.0.11`)
  * `liberatti/ipxa:latest`
- **Git Tagging**: Automatically creates and pushes the release tag `v1.0.x` to the repository.
- **Branch Cleanup**: Automatically deletes the merged source branch (`v1.0.x-rc`) from the remote repository.
- **GitHub Release & Milestone**: Compiles release notes from merged PRs and closed issues, attaches the release notes, publishes the GitHub Release, and closes the corresponding milestone.
