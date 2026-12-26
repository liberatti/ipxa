---
description: Manage 20+ RBL threat feeds, trusted bypass lists, and local MaxMind / ip2asn GeoIP datasets in IPXA.
---

# Threat Feeds & GeoIP

IPXA combines local **GeoIP & ASN** datasets with dynamic **Real-time Blackhole Lists (RBLs)** and **Trusted Bypass** lists, all managed from the Admin Dashboard on port `5001`.

## GeoIP & ASN Datasets

- **MaxMind GeoLite2**: Local country, continent, city, and coordinate resolution without external API latency or per-query quotas.
- **ip2asn**: Fast ASN number, network prefix, and organization name lookup for every IPv4/IPv6 address.
- **Provider Credentials**: Configure optional credentials (IPInfo, MaxMind, I-Blocklist) directly through the Admin Dashboard.

## Reputation & Threat Feeds

IPXA ships with curated threat intelligence feeds covering botnets, scanners, brute-force attackers, anonymizers, and unallocated space:

| Feed | Category |
|---|---|
| **FireHOL Level 1** | Curated high-confidence threat aggregation |
| **Cisco Talos & DShield** | Global IP blacklists and attack telemetry |
| **Abuse.ch Feodo & SSLBL** | Active botnet C2 servers and malicious SSL IPs |
| **Spamhaus DROP** | Don't Route Or Peer advisory netblocks |
| **Emerging Threats & CI Army** | Known compromised hosts and malicious scanners |
| **Blocklist.de & GreenSnow** | SSH, mail, and web brute-force attackers |
| **Binary Defense & BruteForce** | Honeypot attackers and SSH brute-force lists |
| **Tor Project & Cymru Bogons** | Tor exit nodes and unallocated IP ranges |

## Trusted Bypass & Custom CIDR Lists

- **Verified Crawlers & Trusted Networks**: Prevent false positives by keeping search engine bots, CDN ranges, and internal networks on trusted bypass lists (`x-trusted: True`).
- **Real-Time Sync**: Enable, disable, or trigger manual feed synchronization from `/admin/feeds` without restarting the service.
