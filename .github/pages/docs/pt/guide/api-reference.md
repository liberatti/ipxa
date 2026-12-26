---
description: Integre o IPXA usando endpoints REST especializados para metadados completos de IP, checagens de segurança e pontuação headless para proxies.
---

# Referência da API REST

O IPXA disponibiliza três endpoints especializados de consulta de IP autenticados pelo cabeçalho `x-api-key` (ou token JWT Bearer para endpoints administrativos).

## 1. Informação Completa do IP (`/api/ip/info/<ip>`)

Retorna GeoIP completo, descrição do ASN, coordenadas, pontuação de risco e motivos de correspondência nas RBLs.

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

## 2. Verificação de Segurança (`/api/ip/check/<ip>`)

Resposta simplificada focada estritamente na reputação de ameaça, pontuação de risco e lista de feeds disparados.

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

## 3. Decisão Rápida (`/api/ip/quick/<ip>`)

Otimizado para firewalls, proxies reversos e hooks Lua na borda. Retorna a pontuação no JSON e envia os cabeçalhos `x-risk-score`, `x-cache`, `x-country-code` e `x-trusted`.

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
> Os cabeçalhos de resposta como `x-risk-score: 9`, `x-cache: miss`, `x-country-code: CN` e `x-trusted: False` permitem que proxies como NGINX e Apache decidam sem sequer fazer parse do corpo JSON.
