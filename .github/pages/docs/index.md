---
layout: home
title: IPXA — IP Reputation & Network Intelligence Platform
titleTemplate: false
description: Self-hosted, private-by-design threat intelligence platform with sub-5ms IP reputation queries, GeoIP/ASN lookups, and 20+ RBL threat feed orchestrations.

hero:
  name: IPXA
  text: IP Reputation & Network Intelligence Platform
  tagline: Private-by-design threat intelligence aggregation with sub-5ms IP reputation queries, MaxMind & ip2asn GeoIP lookups, and 20+ Real-time Blackhole Lists (RBLs).
  image:
    src: /assets/screenshot-01.png
    alt: IPXA Admin Management Dashboard
  actions:
    - theme: brand
      text: Get Started
      link: /guide/getting-started
    - theme: alt
      text: View on GitHub
      link: https://github.com/liberatti/ipxa

features:
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>'
    title: Intelligent GeoIP & ASN
    details: Local integration with MaxMind and ip2asn datasets for sub-5ms geographical, country code, and ASN lookups without external rate limits.
    link: /guide/feeds-geoip
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
    title: 20+ RBL Threat Feeds
    details: Dynamic orchestration of FireHOL, Cisco Talos, DShield, Abuse.ch, Spamhaus DROP, Emerging Threats, Tor exit nodes, and trusted allowlists.
    link: /guide/feeds-geoip
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
    title: Specialized REST APIs
    details: Tailored endpoints for full IP metadata (/api/ip/info), security checks (/api/ip/check), and headless proxy scoring (/api/ip/quick) at 1,865 req/s.
    link: /guide/api-reference
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>'
    title: Edge Server Lua Hooks
    details: Native Lua hooks for Apache (mod_lua) and OpenResty / Nginx with in-memory shared dict caching and standardized JSON error responses.
    link: /guide/edge-hooks
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>'
    title: 100% Private & On-Premise
    details: Air-gap friendly execution against local datasets and cached RBL feeds. Zero queries, IP addresses, or metadata ever leave your infrastructure.
    link: /guide/getting-started
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>'
    title: Native NXGuard WAF Integration
    details: Powers real-time GeoIP country blocking, RBL pre-flight checks, and trusted feed profiles inside the NXGuard API Gateway & WAF.
    link: https://liberatti.github.io/nxguard/
    linkText: Visit NXGuard
---

## Quick Start

Deploy IPXA in seconds using **Docker Compose**, or install native **RPM** (Enterprise Linux) and **DEB** (Ubuntu) packages.

::: code-group

```yaml [docker-compose.yml]
volumes:
  data:

services:
  ipxa:
    image: liberatti/ipxa:latest
    container_name: ipxa
    environment:
      - API_KEY=dev_api_key
      - JWT_SECRET_KEY=replace-with-a-strong-random-secret
      # - SECURITY_ENABLED=false
    volumes:
      - data:/data
    ports:
      - "5001:5000"
    deploy:
      resources:
        limits:
          memory: 256M
    restart: unless-stopped
```

```bash [Start Stack]
# Start IPXA in the background
docker compose up -d

# Check container status
docker compose ps

# Test quick IP lookup
curl -s -H "x-api-key: dev_api_key" http://localhost:5001/ipxa/api/ip/quick/14.152.94.1
```

```bash [RPM / DEB]
# Download the latest .rpm or .deb package from:
# https://github.com/liberatti/ipxa/releases

# Enterprise Linux (EL8 / EL9 / EL10)
sudo dnf install ./ipxa-*.rpm
sudo systemctl enable --now ipxa

# Ubuntu (22.04 / 24.04 / 26.04)
sudo apt install ./ipxa_*.deb
sudo systemctl enable --now ipxa
```

:::

> [!WARNING]
> Always replace `API_KEY` and `JWT_SECRET_KEY` with strong random values before exposing IPXA outside localhost.

## Console Access

<div class="nxg-access-grid">
<div class="nxg-access-card">
<div class="nxg-card-title">Management Console &amp; Credentials</div>
<div class="nxg-card-sub">Default endpoints and initial administrator login</div>
<div class="nxg-kv-list">
<div class="nxg-kv-row">
<span class="nxg-kv-label">Admin Dashboard</span>
<code class="nxg-kv-code">http://localhost:5001/admin</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">Admin Email</span>
<code class="nxg-kv-code">admin@local</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">Initial Password</span>
<code class="nxg-kv-code">admin</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">Default API Key</span>
<code class="nxg-kv-code">dev_api_key</code>
</div>
</div>
</div>

<div class="nxg-access-card">
<div class="nxg-card-title">Supported Distributions &amp; Next Steps</div>
<div class="nxg-card-sub">Multi-arch containers and native Linux packages</div>
<div class="nxg-pills">
<span class="nxg-pill">Docker: linux/amd64 &amp; arm64</span>
<span class="nxg-pill">RPM: EL8 / EL9 / EL10</span>
<span class="nxg-pill">DEB: Ubuntu 22 / 24 / 26</span>
</div>
<div class="nxg-next-steps">

Recommended setup order:

1. Review architecture & deployment in [Getting Started](/guide/getting-started)
2. Configure RBL & GeoIP datasets in [Threat Feeds & GeoIP](/guide/feeds-geoip)
3. Query reputation endpoints via [REST API Reference](/guide/api-reference)
4. Enforce edge blocking with [Edge Server Hooks](/guide/edge-hooks)

Download packages from [GitHub Releases](https://github.com/liberatti/ipxa/releases).

</div>
</div>
</div>

> [!TIP]
> Change the default `admin` password and rotate `dev_api_key` immediately after your first sign-in.

## ⚖️ Limitation of Liability

**Disclaimer of Warranty**: This software is provided "AS IS", without warranty of any kind, express or implied. The author(s) and contributor(s) shall not be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at Your Own Risk**: You are solely responsible for any decisions made or actions taken based on the data provided by IPXA.

## 📄 License

Licensed under the **Apache License 2.0**. See [LICENSE](https://github.com/liberatti/ipxa/blob/main/LICENSE) for full details.
