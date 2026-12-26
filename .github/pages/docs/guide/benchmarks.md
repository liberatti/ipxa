---
description: Performance and load benchmark results for IPXA under 100 concurrent users.
---

# Benchmarks & Load Tests

IPXA is engineered for high-throughput, low-latency IP reputation lookups with zero external network dependencies during request evaluation.

## Load Test Summary

| Metric | Observed Result |
|---|---|
| **Throughput** | **1,865 req/s** |
| **Concurrency** | **100 concurrent users** |
| **Average Latency** | **~48 ms** (sub-5ms on warm edge cache) |
| **Error Rate** | **0%** |

![IPXA Performance & Load Benchmark](/assets/performance-chart.svg)
