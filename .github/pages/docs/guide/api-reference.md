---
description: Integrate IPXA using specialized REST API endpoints for full IP metadata, security checks, and headless proxy scoring.
---

# REST API Reference

IPXA exposes three specialized IP lookup endpoints authenticated via the `x-api-key` header (or JWT Bearer token for administrative endpoints).

## 1. Full IP Info (`/api/ip/info/<ip>`)

Returns exhaustive GeoIP, ASN description, coordinates, risk score, and matched RBL reasons.

```http
GET /ipxa/api/ip/info/14.152.94.1
x-api-key: dev_api_key
```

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
    "asn_name": "CT-DONGGUAN-IDC CHINANET Guangdong province network",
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

## 2. Security Check (`/api/ip/check/<ip>`)

Simplified response focused strictly on threat reputation, risk score, and feed trigger list.

```http
GET /ipxa/api/ip/check/14.152.94.1
x-api-key: dev_api_key
```

```json
{
  "ip": "14.152.94.1",
  "reasons": [
    "rbl:firehol_level1"
  ],
  "risk_score": 9
}
```

## 3. Quick Decision (`/api/ip/quick/<ip>`)

Optimized for firewalls, reverse proxies, and edge Lua hooks. Returns the risk score in JSON and emits `x-risk-score`, `x-cache`, `x-country-code`, and `x-trusted` response headers.

```http
GET /ipxa/api/ip/quick/14.152.94.1
x-api-key: dev_api_key
```

```json
{
  "risk_score": 9
}
```

> [!TIP]
> Response headers such as `x-risk-score: 9`, `x-cache: miss`, `x-country-code: CN`, and `x-trusted: False` allow proxies like NGINX and Apache to make decisions without even parsing the JSON body.
