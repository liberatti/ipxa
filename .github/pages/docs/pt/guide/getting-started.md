---
description: Implante o IPXA via Docker Compose ou pacotes Linux nativos, entenda o cache local de GeoIP e RBL e faça seu primeiro login no console.
---

# Introdução & Início Rápido

O **IPXA** é uma plataforma privada de agregação de inteligência contra ameaças projetada para consultas de reputação de IP em menos de 5ms, lookups locais de GeoIP/ASN e orquestração automatizada de **mais de 20 listas RBL (Real-time Blackhole Lists)** e listas de bypass confiáveis.

## Como Funciona

Toda avaliação de IP ocorre inteiramente dentro da sua infraestrutura:

1. **Ingestão Local de Bases & Feeds**: o IPXA sincroniza periodicamente bases MaxMind / ip2asn, feeds de ameaças e allowlists em estruturas rápidas em memória.
2. **Pontuação de Risco Ponderada**: IPs consultados passam primeiro pelas listas de bypass confiáveis e depois pelas categorias RBL habilitadas e regras geográficas, gerando um `risk_score` determinístico.
3. **API < 5ms & Aplicação na Borda**: aplicações, proxies reversos e WAFs consultam `/api/ip/quick`, `/api/ip/check` ou `/api/ip/info` via `x-api-key` ou JWT.

![IPXA Dashboard de Gerenciamento Administrativo](/assets/screenshot-01.png)

## Início Rápido com Docker Compose

Crie um arquivo `docker-compose.yml` para executar o IPXA:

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

Inicie o serviço:

```bash
docker compose up -d
```

> [!WARNING]
> Sempre substitua `API_KEY` e `JWT_SECRET_KEY` por valores aleatórios fortes antes de expor o IPXA fora do localhost.

## Primeiro Login no Console

| Configuração | Valor Padrão |
|---|---|
| Painel Administrativo | `http://localhost:5001/admin` |
| E-mail de Admin | `admin@local` |
| Senha Inicial | `admin` |
| Chave de API Padrão | `dev_api_key` |

![Inspetor de Inteligência de IP do IPXA](/assets/screenshot-02.png)

> [!TIP]
> Após entrar, altere a senha padrão e siga para:
> 1. [Feeds de Ameaças & GeoIP](/pt/guide/feeds-geoip) para revisar RBLs e allowlists ativos.
> 2. [Referência da API REST](/pt/guide/api-reference) para integrar os endpoints `/api/ip/*`.
> 3. [Hooks de Servidor na Borda](/pt/guide/edge-hooks) para bloquear tráfego no Apache ou OpenResty / Nginx.
