# IPXA — Developer Guide

Guide for local development, running load tests (`locust`), linting, and building packages (`.rpm` and `.deb`).

---

## 🧪 Running Load Tests (`locust`)

The project includes a load test powered by `locust` in [`tests/locustfile.py`](tests/locustfile.py).

Simulates 100 concurrent users sending 50 requests each to `GET /api/ip/info/{ip}` authenticated via `x-api-key`, downloading and sharding IPs from `config/feed-firehol_level1-network.json`.

> **Prerequisite:** Ensure the IPXA application is running locally (default: `http://localhost:5000`) and install dev dependencies (`pip install -r requirements-dev.txt`).

```bash
# Headless mode: 100 concurrent users, 50 requests per user (5,000 total)
locust -f tests/locustfile.py --headless -u 100 -r 100

# Web UI mode (http://localhost:8089), continuous load (unlimited requests per user)
IPXA_LOAD_REQUESTS_PER_CLIENT=0 locust -f tests/locustfile.py

# Customize target host, feed, API key, or block threshold
IPXA_HOST=http://localhost:5000 \
IPXA_FEED_CONFIG=config/feed-firehol_level1-network.json \
IPXA_API_KEY=dev_api_key \
IPXA_LOAD_REQUESTS_PER_CLIENT=50 \
IPXA_BLOCK_THRESHOLD=1 \
locust -f tests/locustfile.py --headless -u 100 -r 100 --html=load-report.html
```

### 3. Python Lint & Frontend Build

```bash
# Python lint
flake8 . --exclude=web --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 . --exclude=web --count --exit-zero --max-complexity=50 --max-line-length=256 --statistics

# Angular production build
cd web && npm install --legacy-peer-deps && npm run build
```

### 4. Manual API Testing (`api.rest`)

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
