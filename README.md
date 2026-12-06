<div align="center">

<img src="web/assets/logo.png" alt="IPXA Logo" width="84">

# IPXA

**High-Performance Threat Intelligence, GeoIP & RBL Orchestration Platform**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg?style=flat-square)](https://opensource.org/licenses/Apache-2.0)
[![Docker Pulls](https://img.shields.io/docker/pulls/liberatti/ipxa?style=flat-square&logo=docker&logoColor=white&color=2496ED)](https://hub.docker.com/r/liberatti/ipxa)
[![Sponsor](https://img.shields.io/badge/Sponsor-♥-ea4aaa?style=flat-square&logo=github)](https://github.com/sponsors/liberatti)

[Highlights](#-key-highlights) • [Snapshots](#-application-snapshots) • [Quick Deploy](#️-quick-deploy) • [Edge Hooks](#-server-integrations-edge-hooks) • [REST API](#-rest-api-reference) • [Feeds Catalog](#-integrated-feeds-catalog-config)

</div>

---

**IPXA** is a private-by-design platform for threat intelligence aggregation. It provides instant IP reputation queries, GeoIP lookups, and orchestration for **31 pre-configured feeds** (16 Real-time Blackhole Lists, 11 trusted bypass/allowlists, and 4 GeoIP/ASN providers), running entirely on your own infrastructure with zero cloud dependencies and sub-5ms response times.

---

## 📸 Application Snapshots

| Feeds & Reputation Dashboard | IP Intelligence Inspector |
| :---: | :---: |
| ![Feeds Dashboard](.github/pages/src/assets/screenshot-01.png) | ![IP Details Inspector](.github/pages/src/assets/screenshot-02.png) |
| *Manage threat feeds, risk scores, CIDRs, and allowlists with real-time cache stats.* | *Detailed inspection covering GeoIP, ASN, threat scoring, and matched RBL reasons.* |

---

## ⚡ Key Highlights

- 🚀 **Ultra-low Latency**: Sub-5ms local reputation and GeoIP lookups.
- 🔒 **100% Private & On-Premise**: No queries, metadata, or IP addresses ever leave your network. Air-gap friendly.
- 💰 **Zero Cost & No Rate Limits**: Self-hosted alternative to expensive SaaS IP intelligence APIs.
- 🛡️ **RBL & Allowlist Orchestration**: Dynamic ingestion of **31 curated feeds** across threat RBLs, trusted crawlers/CDNs, and GeoIP/ASN databases.
- 🔌 **Edge Server Integrations**: Native Lua middleware hooks for Apache (`mod_lua`) and OpenResty / Nginx.
- 🎨 **Modern Material UI**: Clean Light interface built with Angular Material M3 tokens and responsive mobile cards.
- 🌐 **Multi-Language (i18n)**: Full runtime internationalization supporting English (`en_US`) and Portuguese (`pt_BR`).

---

## 🎨 Admin Management Dashboard

The **Admin Dashboard** (accessible at `/ipxa/admin`) provides a high-contrast web interface for:
- Live threat feed orchestration (remote URL sync or manual CIDR embedding).
- Interactive IP intelligence lookup with GeoIP, ASN, risk evaluation, and matched feeds.
- Full session security with JWT authentication.

### Default Access Credentials

| Variable | Description | Default Value |
| :--- | :--- | :--- |
| `ADMIN_EMAIL` | Administrator login email | `admin@local` |
| `ADMIN_PASSWORD` | Administrator login password | `admin` |
| `API_KEY` | Default API key for service calls | `dev_api_key` |

---

## 🛠️ Quick Deploy

### Docker Compose

```yaml
volumes:
  ipxa_data:

services:
  ipxa:
    image: liberatti/ipxa:latest
    ports:
      - "127.0.0.1:5001:5000"
    environment:
      - ADMIN_PASSWORD=xxxxxxxxxxxxx
      - API_KEY=xxxxxxxxxxxxx
      - IPINFO_TOKEN=xxxxxxxxxxxxx
      - LOGLEVEL=INFO
      - SECURITY_ENABLED=true
      - IBLOCKLIST_USERNAME=xxxxxxxxxxxxx@xxxxxxxxxxxxx.xxx
      - IBLOCKLIST_PASSWORD=xxxxxxxxxxxxx
      - MAXMIND_ACCOUNT_ID=xxxxxxxxxxxxx
      - MAXMIND_LICENSE_KEY=xxxxxxxxxxxxx
    volumes:
      - ipxa_data:/opt/ipxa/data
    deploy:
      resources:
        limits:
          memory: 256M
    restart: unless-stopped
```

Run the container:
```bash
docker compose up -d
```
Access the Dashboard at: **`http://localhost:5001/ipxa/admin`**

---

## 🔗 Server Integrations (Edge Hooks)

IPXA provides native middleware hooks to enforce threat blocking at the web server edge before traffic hits backend application workers. Blocked requests return standardized JSON error payloads with unique `request_id` tracking for security auditing.

### Apache (`mod_lua`)

Evaluate incoming client IPs in Apache using `mod_lua`:

```apacheconf
<VirtualHost *:80>
    ServerName example.com
    DocumentRoot /var/www/html

    # IPXA Access Control Hook
    LuaHookAccessChecker /etc/httpd/lua/ipxa.lua ip_info_check

    # IPXA JSON Error Handler
    Alias /errors /etc/httpd/lua/errors.lua
    <Location /errors>
        SetHandler lua-script
    </Location>
    ErrorDocument 403 /errors
</VirtualHost>
```

*(See [hooks/httpd/](hooks/httpd/) for configuration and Dockerfile).*

### OpenResty / Nginx

Ultra-low latency edge inspection with shared in-memory dictionary caching:

```nginx
http {
    lua_package_path "/usr/local/openresty/lualib/ipxa/?.lua;;";
    lua_shared_dict ip_cache 10m; # In-memory caching

    server {
        listen 80;
        error_page 403 /lua-error;

        location / {
            access_by_lua_file /usr/local/openresty/lualib/ipxa/ip_info_check.lua;
        }

        location = /lua-error {
            internal;
            content_by_lua_file /usr/local/openresty/lualib/ipxa/errors.lua;
        }
    }
}
```

*(See [hooks/openresty/nginx.conf](hooks/openresty/nginx.conf) and [hooks/openresty/Dockerfile](hooks/openresty/Dockerfile) for working examples).*

### Standardized JSON Error Response

```json
{
  "error": "Forbidden",
  "status": 403,
  "request_id": "b10ed3a6f76ad62a75a956ce3e922336",
  "message": "ipxa [block/risk-score]: 172.20.0.1 risk_score=14"
}
```

---

## 📡 REST API Reference

All protected endpoints accept either `x-api-key: dev_api_key` or `Authorization: Bearer <access_token>` (when `SECURITY_ENABLED=true`).

### 1. Authentication (JWT)
`POST /ipxa/api/oauth/login`

```json
{
  "email": "admin@local",
  "password": "admin"
}
```

Response:
```json
{
  "access_token": "<jwt_access_token>",
  "refresh_token": "<jwt_refresh_token>",
  "expires_in": 3600,
  "token_type": "bearer"
}
```

To refresh the access token, call `GET /ipxa/api/oauth/token` with header `Refresh-Token: <refresh_token>`.

### 2. Full IP Info
`GET /ipxa/api/ip/info/{address}`  
Header: `x-api-key: dev_api_key`

Returns complete GeoIP, ASN information, risk score, and matched RBL reasons.

Response headers:
- `x-risk-score: 9`
- `x-cache: miss`
- `x-country-code: CN`
- `x-trusted: False`

```json
{
  "ip": {
    "address": "14.152.94.1",
    "broadcast": "14.152.95.255",
    "network": "14.152.80.0",
    "prefix": 20,
    "version": 4
  },
  "location": {
    "city": null,
    "continent": "Asia",
    "country": "China",
    "country_code": "CN",
    "country_name": "China",
    "geo_score": 70,
    "latitude": 34.7732,
    "longitude": 113.722,
    "region": null
  },
  "organization": {
    "asn_description": "",
    "asn_name": "CT-DongGuan-IDC - CHINANET Guangdong province network",
    "asn_number": 134763
  },
  "security": {
    "reasons": [
      "rbl:firehol_level1"
    ],
    "risk_score": 9,
    "trusted": false
  }
}
```

### 3. Security Check
`GET /ipxa/api/ip/check/{address}`  
Header: `x-api-key: dev_api_key`

Simplified response focused on threat reputation and trigger list.

Response headers:
- `x-risk-score: 9`
- `x-cache: miss`
- `x-trusted: False`

```json
{
  "ip": "14.152.94.1",
  "reasons": [
    "rbl:firehol_level1"
  ],
  "risk_score": 9
}
```

### 4. Quick Decision (Headless)
`GET /ipxa/api/ip/quick/{address}`  
Header: `x-api-key: dev_api_key`

Optimized for firewalls and proxies. Returns risk score in JSON and response headers:
- `x-risk-score: 9`
- `x-cache: miss`
- `x-trusted: False`

```json
{
  "risk_score": 9
}
```

### 5. Feeds & System Stats
- `GET /ipxa/api/feed?type=reputation&page=1&per_page=10` — List feeds (paginated)
- `GET /ipxa/api/feed/{name}` — Export a feed in plain text (`text/plain`)
- `POST /ipxa/api/feed` / `PUT /ipxa/api/feed/{id}` / `DELETE /ipxa/api/feed/{id}` — Manage feeds
- `GET /ipxa/api/config` / `GET /ipxa/api/config/geo` / `GET /ipxa/api/config/stats` — System config and runtime counters

Example `GET /ipxa/api/feed?type=reputation&page=1&per_page=10` response:
```json
{
  "feeds": [
    {
      "id": 1,
      "name": "firehol_level1",
      "type": "reputation",
      "source": "https://iplists.firehol.org/files/firehol_level1.netset",
      "description": "FireHOL Level 1"
    }
  ],
  "pagination": {
    "total": 1,
    "page": 1,
    "per_page": 10
  }
}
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

---

## 📦 Integrated Feeds Catalog (`config/`)

All feeds below are pre-configured in [`config/`](config/) and can be enabled, customized, or extended directly from the Admin Dashboard.

### 🛡️ Reputation & Threat Feeds (16)

| Feed (`name`) | Provider | Format | Risk Score | Interval | Description |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `blocklist_de` | `blocklist.de` | `cdir_text` | `10` | `hourly` | Aggregated IPs reported for recent attacks across multiple services. |
| `bruteforceblocker` | `danger.rulez.sk` | `cdir_text` | `10` | `hourly` | IPs involved in SSH and service brute-force attacks. |
| `feodo_tracker` | `abuse.ch` | `cdir_text` | `10` | `hourly` | Active botnet Command & Control (C2) server IPs tracked by Abuse.ch. |
| `firehol_level1` | `firehol` | `cdir_text` | `9` | `hourly` | Comprehensive low-false-positive blacklist combining fullbogons, Spamhaus, DShield, and malware sources. |
| `sslbl_abuse_ch` | `abuse.ch` | `cdir_text` | `9` | `hourly` | Abuse.ch SSL IP Blacklist identifying IPs linked to malicious SSL certificates and botnets. |
| `talos_intel` | `cisco` | `cdir_text` | `9` | `hourly` | Cisco Talos Intelligence Group IP blacklist. |
| `binarydefense` | `binarydefense` | `cdir_text` | `8` | `hourly` | Attacker IPs detected by globally distributed Binary Defense Artillery honeypots. |
| `cruzit web attacks` | `iblocklist` | `cdir_gz` | `8` | `hourly` | Compromised hosts scanning for vulnerabilities and launching DDoS attacks. |
| `dshield` | `iblocklist` | `cdir_gz` | `8` | `hourly` | SANS DShield known attacker and scanner IP list. |
| `et_compromised` | `proofpoint` | `cdir_text` | `8` | `hourly` | Emerging Threats Open list of compromised hosts and botnet participants. |
| `spamhaus_drop` | `spamhaus` | `cdir_text` | `8` | `hourly` | Spamhaus Don't Route Or Peer (DROP) CIDR blocks controlled by malicious networks. |
| `greensnow` | `greensnow.co` | `cdir_text` | `7` | `hourly` | Globally collected IPs performing brute-force attacks. |
| `ci_bad_guys` | `cinsscore` | `cdir_text` | `6` | `hourly` | CINS Army malicious IP reputation list managed by cinsscore. |
| `dan_tor_exit` | `dan.me.uk` | `cdir_text` | `6` | `hourly` | Tor network Exit Nodes that originate outbound public internet traffic. |
| `cymru_bogons` | `team-cymru` | `cdir_text` | `5` | `hourly` | Team Cymru unallocated/reserved bogon IP ranges. |
| `dan_tor_all` | `dan.me.uk` | `cdir_text` | `4` | `hourly` | Full list of Tor network nodes (Entry, Middle, and Exit). |

### ✅ Bypass & Allowlist Feeds (11)

| Feed (`name`) | Provider | Format | Interval | Description |
| :--- | :--- | :--- | :---: | :--- |
| `cloudflare` | `cloudflare` | `cdir_text` | — | Official Cloudflare reverse proxy edge IP ranges. |
| `uptimerobot` | `uptimerobot` | `cdir_text` | `hourly` | UptimeRobot external monitoring probe locations. |
| `akamai_edge` | `akamai` | `embedded` | — | Akamai edge server infrastructure. |
| `applebot` | `apple` | `embedded` | — | Verified AppleBot search crawler pool. |
| `aws_cloudfront` | `amazon` | `embedded` | — | Amazon CloudFront global distribution nodes. |
| `bingbot` | `microsoft` | `embedded` | — | Verified Microsoft Bing crawler addresses. |
| `duckduckgo_bot` | `duckduckgo` | `embedded` | — | DuckDuckGo indexing and snippet crawler. |
| `pingdom` | `pingdom` | `embedded` | — | SolarWinds Pingdom global monitoring probes. |
| `internal_networks` | `custom` | `embedded` | — | Internal corporate and enterprise subnets. |
| `loopback_vpn` | `custom` | `embedded` | — | Localhost and authorized VPN client pools. |
| `rfc1918_private` | `iana` | `embedded` | — | RFC1918 standard private network allocations. |

### 🌍 GeoIP & ASN Feeds (4)

| Feed (`name`) | Provider | Priority (`geo_score`) | Interval | Description |
| :--- | :--- | :---: | :---: | :--- |
| `maxmind-GeoLite2` | `maxmind` | `90` | `daily` | MaxMind GeoLite2 geolocation & ASN database. |
| `IPInfo Lite` | `ipinfo` | `80` | `daily` | IPInfo Lite GeoIP & ASN dataset. |
| `ip2asn-combined` | `iptoasn` | `70` | `daily` | IPtoASN combined IP-to-ASN & country mapping. |
| `ipverse-country-ip-blocks` | `ipverse` | `60` | `daily` | IPverse country-level IPv4/IPv6 CIDR blocks. |

---

## 🧪 Testing

IPXA includes automated unit tests and end-to-end (E2E) browser tests powered by `pytest` and `playwright`.

### 1. Unit Tests

Fast, isolated tests for backend utilities and validation logic without browser or external service dependencies:

```bash
pytest -m unit -v
```

### 2. End-to-End (E2E) Tests

Playwright-driven browser tests validating user journeys (authentication, dashboard navigation, UI error feedback, and
IP inspection):

> **Recording:** 
```commandline
playwright codegen http://localhost:5000/ipxa/login --target pytho
```

> **Prerequisite:** Ensure the IPXA application is running (default: `http://localhost:5000` or via `APP_BASE_URL`).



```bash
pytest -m e2e -v

# Video and trace
pytest -m e2e --video on --tracing on --output=test-results/

# Run with a visible browser window
pytest tests/e2e/ -v --headed
```

### 3. API Testing with `api.rest`

IPXA includes an [api.rest](api.rest) file for testing endpoints directly in VS Code / IDEs using the REST Client extension.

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

---

## ⚖️ Limitation of Liability

**Disclaimer of Warranty**: This software is provided "AS IS", without warranty of any kind, express or implied. The author(s) and contributor(s) shall not be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at Your Own Risk**: You are solely responsible for any decisions made or actions taken based on the data provided by IPXA.

---

## 📄 License

This project is licensed under the Apache License 2.0. See the [LICENSE](LICENSE) file for details.
