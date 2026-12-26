---
layout: home
title: IPXA — Plataforma de Reputação de IP & Inteligência de Rede
titleTemplate: false
description: Plataforma privada de inteligência contra ameaças com consultas de reputação de IP em menos de 5ms, GeoIP/ASN e orquestração de mais de 20 feeds RBL.

hero:
  name: IPXA
  text: Plataforma de Reputação de IP & Inteligência de Rede
  tagline: Agregação privada de inteligência contra ameaças com consultas de reputação em menos de 5ms, GeoIP via MaxMind & ip2asn e mais de 20 listas RBL (Real-time Blackhole Lists).
  image:
    src: /assets/screenshot-01.png
    alt: IPXA Dashboard de Gerenciamento Administrativo
  actions:
    - theme: brand
      text: Primeiros Passos
      link: /pt/guide/getting-started
    - theme: alt
      text: Ver no GitHub
      link: https://github.com/liberatti/ipxa

features:
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>'
    title: GeoIP & ASN Inteligente
    details: Integração local com bases MaxMind e ip2asn para consultas ultrarrápidas (< 5ms) de localização geográfica, código de país e ASN sem limites externos.
    link: /pt/guide/feeds-geoip
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
    title: +20 Feeds de Ameaças RBL
    details: Orquestração dinâmica de FireHOL, Cisco Talos, DShield, Abuse.ch, Spamhaus DROP, Emerging Threats, nós Tor e listas de bypass confiáveis.
    link: /pt/guide/feeds-geoip
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
    title: APIs REST Especializadas
    details: Endpoints dedicados para metadados completos (/api/ip/info), checagens de segurança (/api/ip/check) e decisão rápida (/api/ip/quick) a 1.865 req/s.
    link: /pt/guide/api-reference
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>'
    title: Hooks Lua na Borda
    details: Hooks nativos em Lua para Apache (mod_lua) e OpenResty / Nginx com cache em memória compartilhada e respostas de erro JSON padronizadas.
    link: /pt/guide/edge-hooks
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>'
    title: 100% Privado & On-Premise
    details: Processamento local pronto para ambientes air-gap. Nenhuma consulta, endereço IP ou metadado sai da sua própria infraestrutura.
    link: /pt/guide/getting-started
  - icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>'
    title: Integração Nativa com NXGuard
    details: Alimenta bloqueio geográfico GeoIP, pré-validação RBL e perfis de feeds confiáveis diretamente no API Gateway & WAF NXGuard.
    link: https://liberatti.github.io/nxguard/pt/
    linkText: Acessar NXGuard
---

## Início Rápido

Suba o IPXA em segundos via **Docker Compose**, ou instale os pacotes nativos **RPM** (Enterprise Linux) e **DEB** (Ubuntu).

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

```bash [Subir Stack]
# Iniciar IPXA em segundo plano
docker compose up -d

# Verificar status do container
docker compose ps

# Testar consulta rápida de IP
curl -s -H "x-api-key: dev_api_key" http://localhost:5001/ipxa/api/ip/quick/14.152.94.1
```

```bash [RPM / DEB]
# Baixe o pacote .rpm ou .deb mais recente em:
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
> Sempre substitua `API_KEY` e `JWT_SECRET_KEY` por segredos aleatórios fortes antes de expor o IPXA fora do localhost.

## Acesso ao Console

<div class="nxg-access-grid">
<div class="nxg-access-card">
<div class="nxg-card-title">Console de Gestão &amp; Credenciais</div>
<div class="nxg-card-sub">Endpoints padrão e login inicial do administrador</div>
<div class="nxg-kv-list">
<div class="nxg-kv-row">
<span class="nxg-kv-label">Painel Administrativo</span>
<code class="nxg-kv-code">http://localhost:5001/admin</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">E-mail de Admin</span>
<code class="nxg-kv-code">admin@local</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">Senha Inicial</span>
<code class="nxg-kv-code">admin</code>
</div>
<div class="nxg-kv-row">
<span class="nxg-kv-label">Chave de API Padrão</span>
<code class="nxg-kv-code">dev_api_key</code>
</div>
</div>
</div>

<div class="nxg-access-card">
<div class="nxg-card-title">Distribuições &amp; Próximos Passos</div>
<div class="nxg-card-sub">Containers multi-arch e pacotes nativos Linux</div>
<div class="nxg-pills">
<span class="nxg-pill">Docker: linux/amd64 &amp; arm64</span>
<span class="nxg-pill">RPM: EL8 / EL9 / EL10</span>
<span class="nxg-pill">DEB: Ubuntu 22 / 24 / 26</span>
</div>
<div class="nxg-next-steps">

Ordem recomendada de configuração:

1. Veja arquitetura e implantação em [Introdução & Início Rápido](/pt/guide/getting-started)
2. Configure feeds RBL e GeoIP em [Feeds de Ameaças & GeoIP](/pt/guide/feeds-geoip)
3. Consulte os endpoints em [Referência da API REST](/pt/guide/api-reference)
4. Aplique bloqueios na borda com [Hooks de Servidor na Borda](/pt/guide/edge-hooks)

Baixe os pacotes em [GitHub Releases](https://github.com/liberatti/ipxa/releases).

</div>
</div>
</div>

> [!TIP]
> Altere a senha padrão `admin` e rotacione a chave `dev_api_key` imediatamente após o primeiro acesso.

## ⚖️ Limitação de Responsabilidade

**Isenção de Garantia**: Este software é fornecido "COMO ESTÁ" (*AS IS*), sem qualquer garantia expressa ou implícita. Os autores e contribuidores não se responsabilizam por quaisquer reclamações, danos ou outras responsabilidades decorrentes do uso ou de quaisquer negociações relacionadas ao software.

**Uso por Sua Conta e Risco**: Você é o único responsável por quaisquer decisões tomadas ou ações executadas com base nos dados fornecidos pelo IPXA.

## 📄 Licença

Licenciado sob a **Apache License 2.0**. Consulte o arquivo [LICENSE](https://github.com/liberatti/ipxa/blob/main/LICENSE) para todos os detalhes.
