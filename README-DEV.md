# IPXA — Developer Guide

Guide for local development, running tests (`pytest`), linting, and building packages (`.rpm` and `.deb`).

---

## 🧪 Running Tests (`pytest`)

The project includes unit tests and End-to-End (E2E) tests powered by `pytest` and `playwright` (configured in [`pytest.ini`](pytest.ini)).

### 1. Unit Tests

Fast, isolated tests for backend utilities and validation logic without browser or external service dependencies:

```bash
pytest -m unit -v
```

### 2. End-to-End (E2E) Tests

Playwright-driven browser tests validating full user journeys (authentication, dashboard navigation, UI error feedback, and IP inspection).

> **Prerequisite:** Ensure the IPXA application is running (default: `http://localhost:5000` or configured via `APP_BASE_URL`).

```bash
# Run all E2E tests
pytest -m e2e -v

# Record video and trace artifacts
pytest -m e2e --video on --tracing on --output=test-results/

# Run with a visible browser window
pytest tests/e2e/ -v --headed
```

Record new browser scenarios with Playwright:

```bash
playwright codegen http://localhost:5000/ipxa/login --target python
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
