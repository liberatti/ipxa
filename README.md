<div align="center">

<img src="web/assets/logo.png" alt="IPXA Logo" width="84">

# IPXA

**High-Performance Threat Intelligence, GeoIP & RBL Orchestration Platform**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg?style=flat-square)](https://opensource.org/licenses/Apache-2.0)
[![Docker Pulls](https://img.shields.io/docker/pulls/liberatti/ipxa?style=flat-square&logo=docker&logoColor=white&color=2496ED)](https://hub.docker.com/r/liberatti/ipxa)
[![Docs](https://img.shields.io/badge/Docs-GitHub%20Pages-0ea5e9?style=flat-square&logo=github)](https://liberatti.github.io/ipxa/)
[![Sponsor](https://img.shields.io/badge/Sponsor-♥-ea4aaa?style=flat-square&logo=github)](https://github.com/sponsors/liberatti)

[Highlights](#-key-highlights) • [Snapshots](#-application-snapshots) • [Performance](#-performance--load-benchmark) • [Quick Deploy](#️-quick-deploy) • [Edge Hooks](#-server-integrations-edge-hooks) • [REST API](#-rest-api-reference) • [Feeds Catalog](#-integrated-feeds-catalog-config) • [Developer Guide](README-DEV.md)

</div>

---

**IPXA** is a private-by-design platform for threat intelligence aggregation. It provides instant IP reputation queries, GeoIP lookups, and orchestration for **31 pre-configured feeds** (16 Real-time Blackhole Lists, 11 trusted bypass/allowlists, and 4 GeoIP/ASN providers), running entirely on your own infrastructure with zero cloud dependencies and high-throughput in-memory lookups.

---

## 📸 Application Snapshots

| Feeds & Reputation Dashboard | IP Intelligence Inspector |
| :---: | :---: |
| ![Feeds Dashboard](.github/pages/src/assets/screenshot-01.png) | ![IP Details Inspector](.github/pages/src/assets/screenshot-02.png) |
| *Manage threat feeds, risk scores, CIDRs, and allowlists with real-time cache stats.* | *Detailed inspection covering GeoIP, ASN, threat scoring, and matched RBL reasons.* |

---

## 📊 Performance & Load Benchmark

<!-- PERF_SUMMARY_START -->
Tested with **100 simultaneous users** (56,295 requests): **1,865 req/s** throughput, **45 ms** typical response time, and **100.00%** success rate.
<!-- PERF_SUMMARY_END -->

<div align="center">

![IPXA Performance Benchmark](.github/pages/src/assets/performance-chart.svg)

</div>

- **Throughput (`req/s`)**: How many IP lookups the server handles per second.
- **Min / Avg**: Fastest (cached) and overall average response time in milliseconds.
- **p95 Latency**: Response time under which `95%` of all requests finish.
- **Success Rate**: Percentage of requests completed with HTTP `200 OK` without errors.

---

## ⚡ Key Highlights

- 🚀 **High Throughput & Low Latency**: In-memory `PyTricia` radix lookups + thread-safe `TTLCache` (`1,500+ req/s` sustained).
- 🔒 **100% Private & On-Premise**: No queries, metadata, or IP addresses ever leave your network. Air-gap friendly.
- 💰 **Zero Cost & No Rate Limits**: Self-hosted alternative to expensive SaaS IP intelligence APIs.
- 🛡️ **RBL & Allowlist Orchestration**: Dynamic ingestion of **31 curated feeds** across threat RBLs, trusted crawlers/CDNs, and GeoIP/ASN databases.
- 🔌 **Edge Server Integrations**: Native Lua middleware hooks for Apache (`mod_lua`) and OpenResty / Nginx.
- 🎨 **Modern Material UI**: Clean Light interface built with Angular Material M3 tokens and responsive mobile cards.
- 🌐 **Multi-Language (i18n)**: Full runtime internationalization supporting English (`en_US`) and Portuguese (`pt_BR`).

---

## 🎨 Admin Management Dashboard

The **Admin Dashboard** (accessible at `/ipxa/admin`) provides a high-contrast web interface for:
- Live threat feed orchestration (remote URL sync, manual CIDR embedding, and per-provider credentials for `ipinfo`, `iblocklist`, and `maxmind`).
- Interactive IP intelligence lookup with GeoIP, ASN, risk evaluation, and matched feeds.
- Full session security with JWT authentication (`HttpOnly` refresh cookie + in-memory access token).

> [!WARNING]
> Change the default `ADMIN_PASSWORD`, `API_KEY`, and `JWT_SECRET_KEY` before exposing IPXA outside localhost.

| Variable | Description | Default Value |
| :--- | :--- | :--- |
| `ADMIN_EMAIL` | Administrator login email | `admin@local` |
| `ADMIN_PASSWORD` | Administrator login password | `admin` |
| `API_KEY` | Default API key for service calls | `dev_api_key` |

---

## 🧠 How It Works

```mermaid
flowchart LR
    A["Edge Proxy (Nginx / Apache)"] -->|"GET /api/ip/info or /quick"| B["IPXA API (Gunicorn + TTLCache)"]
    B -->|"In-Memory Radix Lookup"| C["PyTricia (RBL & GeoIP)"]
    C -->|"O(1) Row Fetch & Enrichment"| D["SQLite + MaxMind .mmdb"]
    E["Scheduled Sync (6h)"] -->|"Updates Feeds"| D
```

---

## 🛠️ Quick Deploy

### Docker Compose

```yaml
volumes:
  data:

services:
  app:
    image: liberatti/ipxa:latest
    ports:
      - "5000:5000"
    environment:
      - ADMIN_PASSWORD=change-me
      - API_KEY=change-me
      - JWT_SECRET_KEY=${JWT_SECRET_KEY:-change-me-in-production}
      - LOGLEVEL=INFO
      - SECURITY_ENABLED=true
    volumes:
      - data:/data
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
Access the Dashboard at: **`http://localhost:5000/ipxa`**

<details>
<summary><strong>Optional Environment Variables (Performance & GeoIP Providers)</strong></summary>

| Variable | Description | Default |
| :--- | :--- | :--- |
| `WORKERS` / `THREADS` | Gunicorn worker processes & threads per worker | `4` / `4` |
| `CACHE_SIZE` / `CACHE_TTL` | Max cached IP entries per worker & TTL (seconds) | `10000` / `30` |
| `MAXMIND_ACCOUNT_ID` / `MAXMIND_LICENSE_KEY` | Credentials for MaxMind GeoLite2 `.mmdb` sync | `None` |
| `IPINFO_TOKEN` | API token for IPInfo Lite GeoIP dataset | `None` |
| `IBLOCKLIST_USERNAME` / `IBLOCKLIST_PASSWORD` | Credentials for iBlocklist feeds | `None` |

</details>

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

<details>
<summary><strong>Example <code>GET /ipxa/api/ip/info/14.152.94.1</code> JSON response</strong></summary>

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

</details>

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

<details>
<summary><strong>Example <code>GET /ipxa/api/feed?type=reputation&page=1&per_page=10</code> JSON response</strong></summary>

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

</details>

---

## 📦 Integrated Feeds Catalog (`config/`)

All feeds below are pre-configured in [`config/`](config/) and can be enabled, customized, or extended directly from the Admin Dashboard.

<details>
<summary><strong>View all 31 pre-configured feeds (16 Reputation, 11 Bypass, 4 GeoIP/ASN)</strong></summary>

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

</details>

---

## ⚖️ Limitation of Liability

**Disclaimer of Warranty**: This software is provided "AS IS", without warranty of any kind, express or implied. The author(s) and contributor(s) shall not be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at Your Own Risk**: You are solely responsible for any decisions made or actions taken based on the data provided by IPXA.

---

## 📄 License

This project is licensed under the Apache License 2.0. See the [LICENSE](LICENSE) file for details.
