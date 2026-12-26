---
description: Deploy IPXA with Docker Compose or native Linux packages, understand how local GeoIP and RBL caching works, and complete your first console sign-in.
---

# Introduction & Quick Start

**IPXA** is a private-by-design threat intelligence aggregation platform built for sub-5ms IP reputation queries, local GeoIP/ASN lookups, and automated orchestration of **20+ Real-time Blackhole Lists (RBLs)** and trusted bypass feeds.

## How It Works

Every IP evaluation runs entirely inside your own infrastructure:

1. **Local Dataset & Feed Ingestion**: IPXA periodically synchronizes MaxMind / ip2asn databases, threat feeds, and allowlists into fast in-memory structures.
2. **Weighted Risk Scoring**: Incoming IPs are checked against trusted bypass lists first, then evaluated across enabled RBL categories and geographic rules to produce a deterministic `risk_score`.
3. **Sub-5ms API & Edge Enforcement**: Applications, reverse proxies, and WAFs query `/api/ip/quick`, `/api/ip/check`, or `/api/ip/info` with `x-api-key` or JWT authentication.

![IPXA Admin Management Dashboard](/assets/screenshot-01.png)

## Quick Start with Docker Compose

Create a `docker-compose.yml` file to run IPXA:

```yaml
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

Start the service:

```bash
docker compose up -d
```

> [!WARNING]
> Always replace `API_KEY` and `JWT_SECRET_KEY` with strong random values before exposing IPXA outside localhost.

## First Console Sign-In

| Setting | Default Value |
|---|---|
| Admin Dashboard | `http://localhost:5001/admin` |
| Admin Email | `admin@local` |
| Initial Password | `admin` |
| Default API Key | `dev_api_key` |

![IPXA IP Intelligence Inspector](/assets/screenshot-02.png)

> [!TIP]
> After signing in, change the default password and continue with:
> 1. [Threat Feeds & GeoIP](/guide/feeds-geoip) to review active RBLs and allowlists.
> 2. [REST API Reference](/guide/api-reference) to integrate `/api/ip/*` endpoints.
> 3. [Edge Server Hooks](/guide/edge-hooks) to enforce blocking at Apache or OpenResty / Nginx.
