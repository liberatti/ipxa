---
description: Gerencie mais de 20 feeds RBL de ameaças, listas de bypass confiáveis e bases locais MaxMind / ip2asn no IPXA.
---

# Feeds de Ameaças & GeoIP

O IPXA combina bases locais de **GeoIP & ASN** com **Real-time Blackhole Lists (RBLs)** dinâmicas e listas de **Bypass Confiável**, tudo gerenciado pelo Painel Administrativo na porta `5001`.

## Bases GeoIP & ASN

- **MaxMind GeoLite2**: resolução local de país, continente, cidade e coordenadas sem latência de APIs externas ou limites de requisição.
- **ip2asn**: consulta rápida de número ASN, prefixo de rede e nome da organização para cada endereço IPv4/IPv6.
- **Credenciais de Provedores**: configure credenciais opcionais (IPInfo, MaxMind, I-Blocklist) diretamente pelo Painel Administrativo.

## Feeds de Reputação & Ameaças

O IPXA já vem configurado com feeds curados cobrindo botnets, scanners, ataques de força bruta, anonimizadores e blocos não alocados:

| Feed | Categoria |
|---|---|
| **FireHOL Level 1** | Agregação curada de ameaças de alta confiança |
| **Cisco Talos & DShield** | Blacklists globais de IP e telemetria de ataques |
| **Abuse.ch Feodo & SSLBL** | Servidores C2 de botnets ativos e IPs SSL maliciosos |
| **Spamhaus DROP** | Blocos de rede *Don't Route Or Peer* |
| **Emerging Threats & CI Army** | Hosts comprometidos conhecidos e scanners maliciosos |
| **Blocklist.de & GreenSnow** | Atacantes de força bruta SSH, e-mail e web |
| **Binary Defense & BruteForce** | Atacantes de honeypots e listas de força bruta SSH |
| **Tor Project & Cymru Bogons** | Nós de saída Tor e faixas de IP não alocadas |

## Bypass Confiável & Listas CIDR Customizadas

- **Crawlers Verificados & Redes Confiáveis**: evite falsos positivos mantendo bots de busca, faixas de CDN e redes internas em listas de bypass (`x-trusted: True`).
- **Sincronização em Tempo Real**: habilite, desabilite ou force a sincronização manual dos feeds em `/admin/feeds` sem reiniciar o serviço.
