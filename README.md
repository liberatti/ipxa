<div align="center">

<img src="web/assets/logo.png" alt="IPXA Logo" width="88">

# IPXA

### IP Reputation, GeoIP & RBL Threat Intelligence Platform

**Self-hosted, private-by-design threat intelligence aggregation with sub-5ms IP reputation queries, MaxMind & ip2asn GeoIP/ASN lookups, and orchestration for 31 curated RBL and allowlist feeds.**

[![Documentation](https://img.shields.io/badge/Docs-User%20Guide-0079B8.svg?style=flat-square&logo=readthedocs&logoColor=white)](https://liberatti.github.io/ipxa/)
[![License](https://img.shields.io/badge/License-Apache%202.0-2563EB.svg?style=flat-square)](LICENSE)
[![Docker Pulls](https://img.shields.io/docker/pulls/liberatti/ipxa?style=flat-square&logo=docker&logoColor=white&color=0EA5E9)](https://hub.docker.com/r/liberatti/ipxa)
![Platforms](https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-1E293B?style=flat-square&logo=linux&logoColor=white)
[![RPM Packages](https://img.shields.io/badge/RPM-EL8%20%7C%20EL9%20%7C%20EL10-10B981?style=flat-square&logo=redhat&logoColor=white)](https://github.com/liberatti/ipxa/releases)
[![DEB Packages](https://img.shields.io/badge/DEB-Ubuntu%2022%20%7C%2024%20%7C%2026-E95420?style=flat-square&logo=ubuntu&logoColor=white)](https://github.com/liberatti/ipxa/releases)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%99%A5-EA4AAA?style=flat-square&logo=github)](https://github.com/sponsors/liberatti)

[User Guide](https://liberatti.github.io/ipxa/) •
[Key Capabilities](#-key-capabilities) •
[Architecture](#%EF%B8%8F-architecture) •
[Quick Start](#-quick-start) •
[Visual Tour](#-visual-tour) •
[Edge Hooks](#-server-integrations-edge-hooks) •
[REST API](#-rest-api-reference) •
[Feeds Catalog](#-integrated-feeds-catalog-config) •
[Developer Guide](README-DEV.md) •
[Security Policy](SECURITY.md)

</div>

---

## ✨ Why IPXA?

Checking IP reputation against third-party SaaS APIs introduces network latency, per-request billing, rate limits, and privacy exposure. **IPXA** brings the entire threat intelligence pipeline inside your own infrastructure — combining in-memory `PyTricia` radix lookups, thread-safe `TTLCache`, **31 pre-configured feeds** (16 RBLs, 11 trusted allowlists, 4 GeoIP/ASN providers), and a bilingual (`en_US` / `pt_BR`) Angular Material management console.

---

## 🚀 Key Capabilities

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🌍 Local GeoIP & ASN Enrichment</h3>
      <p>Zero-latency integration with <strong>MaxMind GeoLite2</strong>, <strong>IPInfo Lite</strong>, <strong>ip2asn</strong>, and <strong>IPverse</strong> datasets for country, continent, coordinate, and ASN resolution without external API rate limits.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🛡️ 31 Curated RBL & Allowlist Feeds</h3>
      <p>Automated synchronization of <strong>16 threat feeds</strong> (FireHOL, Cisco Talos, DShield, Abuse.ch Feodo & SSLBL, Spamhaus DROP, Emerging Threats, Tor) and <strong>11 trusted bypass lists</strong> (Cloudflare, Bingbot, Applebot, RFC1918).</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>⚡ High-Throughput Specialized APIs</h3>
      <p>In-memory <code>PyTricia</code> radix tree + <code>TTLCache</code> delivering <strong>1,865 req/s</strong> across dedicated endpoints for full metadata (<code>/info</code>), security checks (<code>/check</code>), and headless proxy scoring (<code>/quick</code>).</p>
    </td>
    <td width="50%" valign="top">
      <h3>🔌 Native Edge Server Lua Hooks</h3>
      <p>Drop-in middleware hooks for <strong>Apache (<code>mod_lua</code>)</strong> and <strong>OpenResty / Nginx</strong> with shared in-memory caching and standardized JSON <code>403 Forbidden</code> error responses with unique <code>request_id</code> tracking.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🎨 Modern Admin Console & Auth</h3>
      <p>Responsive Angular Material M3 dashboard for live feed curation, CIDR embedding, provider credentials, and interactive IP inspection — secured with JWT (<code>HttpOnly</code> refresh cookie) and <code>x-api-key</code>.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🔒 100% Private & NXGuard Ready</h3>
      <p>Air-gap friendly execution where zero queries, IP addresses, or metadata ever leave your network. Powers real-time GeoIP and RBL pre-flight checks natively inside <a href="https://liberatti.github.io/nxguard/">NXGuard WAF</a>.</p>
    </td>
  </tr>
</table>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A["Edge Proxy (Nginx / Apache / NXGuard)"] -->|"GET /api/ip/info or /quick"| B["IPXA API (Gunicorn + TTLCache)"]
    B -->|"In-Memory Radix Lookup"| C["PyTricia (RBL & GeoIP)"]
    C -->|"O(1) Row Fetch & Enrichment"| D["SQLite + MaxMind .mmdb"]
    E["Scheduled Sync (Hourly / Daily)"] -->|"Updates Feeds"| D
```

- **Lookup Path**: Requests hit `TTLCache` first; on cache miss, `PyTricia` evaluates trusted bypass lists, active RBLs, and GeoIP/ASN prefixes in memory, returning both JSON and lightweight `x-risk-score` / `x-country-code` / `x-trusted` headers.
- **Control Plane**: The Flask REST API and Angular dashboard manage feed schedules, custom CIDR lists, and provider credentials without restarting workers.

---

## 🚦 Quick Start

### Option 1: Docker Compose (Recommended)

```yaml
volumes:
  data:

services:
  ipxa:
    image: liberatti/ipxa:latest
    container_name: ipxa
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

```bash
docker compose up -d
```

- **Admin Dashboard:** [http://localhost:5000/ipxa](http://localhost:5000/ipxa)
- **Initial Credentials:** `admin@local` / `admin`
- **Default API Key:** `dev_api_key`

> [!IMPORTANT]
> Always replace `ADMIN_PASSWORD`, `API_KEY`, and `JWT_SECRET_KEY` with strong random values before exposing IPXA outside localhost.

### Option 2: Native Linux Packages (RPM & DEB)

Pre-built packages for **Enterprise Linux 8 / 9 / 10 (`.rpm`)** and **Ubuntu 22.04 / 24.04 / 26.04 (`.deb`)** are published with every release on **[GitHub Releases](https://github.com/liberatti/ipxa/releases)**:

```bash
# Enterprise Linux (EL8 / EL9 / EL10)
sudo dnf install ./ipxa-*.rpm && sudo systemctl enable --now ipxa

# Ubuntu (22.04 / 24.04 / 26.04)
sudo apt install ./ipxa_*.deb && sudo systemctl enable --now ipxa
```

---

## 📸 Visual Tour

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>Feeds &amp; Reputation Dashboard</strong><br>
      <sub>Manage threat feeds, risk scores, CIDRs, and allowlists with real-time cache stats.</sub><br><br>
      <img src=".github/pages/docs/public/assets/screenshot-01.png" alt="IPXA Feeds Dashboard">
    </td>
    <td width="50%" valign="top">
      <strong>IP Intelligence Inspector</strong><br>
      <sub>Detailed inspection covering GeoIP, ASN, threat scoring, and matched RBL reasons.</sub><br><br>
      <img src=".github/pages/docs/public/assets/screenshot-02.png" alt="IPXA IP Details Inspector">
    </td>
  </tr>
</table>

### Performance & Load Benchmark

<!-- PERF_SUMMARY_START -->
Tested with **100 simultaneous users** (56,295 requests): **1,865 req/s** throughput, **45 ms** typical response time, and **100.00%** success rate.
<!-- PERF_SUMMARY_END -->

<div align="center">

![IPXA Performance Benchmark](.github/pages/docs/public/assets/performance-chart.svg)

</div>

| Metric | Meaning |
| :--- | :--- |
| **Throughput (`req/s`)** | IP reputation lookups handled per second under load |
| **Min / Avg** | Fastest (cached) and overall average response time in milliseconds |
| **p95 Latency** | Latency ceiling under which `95%` of all requests complete |
| **Success Rate** | Percentage of requests completed with HTTP `200 OK` and zero errors |

---

## ⚙️ Configuration

| Variable | Default | Description |
| :--- | :--- | :--- |
| `ADMIN_EMAIL` | `admin@local` | Initial administrator login email |
| `ADMIN_PASSWORD` | `admin` | Initial administrator login password |
| `API_KEY` | `dev_api_key` | Default API key for `x-api-key` service authentication |
| `JWT_SECRET_KEY` | *(required in prod)* | Secret used to sign JWT tokens consistently across all Gunicorn workers |
| `SECURITY_ENABLED` | `true` | Enable/disable authentication enforcement on API endpoints |
| `WORKERS` / `THREADS` | `4` / `4` | Gunicorn worker processes and threads per worker |
| `CACHE_SIZE` / `CACHE_TTL` | `10000` / `30` | Maximum cached IP entries per worker and TTL in seconds |
| `MAXMIND_ACCOUNT_ID` / `MAXMIND_LICENSE_KEY` | `None` | Credentials for MaxMind GeoLite2 `.mmdb` sync |
| `IPINFO_TOKEN` | `None` | API token for IPInfo Lite GeoIP dataset |
| `IBLOCKLIST_USERNAME` / `IBLOCKLIST_PASSWORD` | `None` | Credentials for iBlocklist feeds |

---

## 🔗 Server Integrations (Edge Hooks)

IPXA provides native Lua hooks to enforce IP blocking at the web server edge before traffic reaches backend workers.

### Apache (`mod_lua`)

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

*Full setup and Dockerfile in [hooks/httpd/](hooks/httpd/).*

### OpenResty / Nginx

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

*Full example in [hooks/openresty/nginx.conf](hooks/openresty/nginx.conf) and [hooks/openresty/Dockerfile](hooks/openresty/Dockerfile).*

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

Protected endpoints accept either `x-api-key: <api_key>` or `Authorization: Bearer <access_token>` (when `SECURITY_ENABLED=true`).

| Endpoint | Purpose | Response Headers |
| :--- | :--- | :--- |
| `POST /ipxa/api/oauth/login` | Authenticate and receive JWT `access_token` + `HttpOnly` refresh cookie | — |
| `GET /ipxa/api/oauth/token` | Rotate refresh token and issue a fresh `access_token` | — |
| `GET /ipxa/api/ip/info/{ip}` | Full GeoIP, ASN, risk score, and matched RBL reasons | `x-risk-score`, `x-cache`, `x-country-code`, `x-trusted` |
| `GET /ipxa/api/ip/check/{ip}` | Compact threat reputation, risk score, and trigger list | `x-risk-score`, `x-cache`, `x-trusted` |
| `GET /ipxa/api/ip/quick/{ip}` | Headless firewall/proxy decision (`{"risk_score": 9}`) | `x-risk-score`, `x-cache`, `x-trusted` |
| `GET /ipxa/api/feed` | List, export (`text/plain`), create, update, or delete feeds | — |
| `GET /ipxa/api/config/stats` | System configuration, GeoIP status, and runtime cache stats | — |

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

<details>
<summary><strong>Example <code>GET /ipxa/api/ip/check/14.152.94.1</code> and <code>/quick/14.152.94.1</code> responses</strong></summary>

```json
// GET /ipxa/api/ip/check/14.152.94.1
{
  "ip": "14.152.94.1",
  "reasons": [
    "rbl:firehol_level1"
  ],
  "risk_score": 9
}
```

```json
// GET /ipxa/api/ip/quick/14.152.94.1
{
  "risk_score": 9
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

## 🛠️ Contributing & Developer Documentation

Looking to run IPXA locally, build `.rpm` / `.deb` packages, execute Locust benchmarks, edit the VitePress docs, or understand the CI/CD release pipeline?

👉 Read the **[Developer & Maintainer Guide (README-DEV.md)](README-DEV.md)**.

---

## ⚖️ Limitation of Liability

**Disclaimer of Warranty**: This software is provided "AS IS", without warranty of any kind, express or implied. The author(s) and contributor(s) shall not be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at Your Own Risk**: You are solely responsible for any decisions made or actions taken based on the data provided by IPXA.

---

## 📄 License

Licensed under the **Apache License 2.0**. See [LICENSE](LICENSE) for full details.

<div align="center">
  <sub>Developed with ❤️ by <strong>Gustavo Liberatti</strong></sub>
</div>
