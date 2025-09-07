# Observability Week-1 Lab (LGTM + OpenTelemetry)

Spin up a local **Grafana LGTM** stack (Loki, Grafana, Tempo, Prometheus) and a tiny **FastAPI** service instrumented with **OpenTelemetry**. Practice **logs → metrics → traces** with correlation, dashboards, and incident drills.

## Stack
- **Grafana** (UI) — http://localhost:3000 (admin/admin)
- **Prometheus** (metrics) — http://localhost:9090
- **Loki** (logs) — http://localhost:3100
- **Tempo** (traces) — http://localhost:3200
- **OTel Collector** — OTLP gRPC/HTTP on 4317/4318
- **FastAPI app** — http://localhost:8000

## Quickstart
```bash
docker compose up -d --build

# generate traffic
for i in {1..200}; do curl -s localhost:8000/work >/dev/null; done
```

Login to Grafana (admin/admin) → add panels with:
- **Errors**: `sum(increase(http_requests_total{status="500"}[5m]))`
- **Throughput (RPS)**: `sum(rate(http_requests_total[1m]))`
- **p95 latency**:
  ```
  histogram_quantile(
    0.95,
    sum(rate(request_latency_seconds_bucket[5m])) by (le)
  )
  ```

**Logs (Loki/LogQL):**
```
{service="fastapi-demo"} | json | level="ERROR"
```

**Traces (Tempo):** Explore → Tempo → search `service.name=fastapi-demo`. Open a trace → **View Logs** to correlate with Loki.

## Simulate Incidents
```bash
seq 1 500 | xargs -I{} -n1 -P8 curl -s localhost:8000/work >/dev/null
```
Watch error rate & p95 climb, then use Tempo to pinpoint slow spans and Loki to read correlated logs.

## Structure
```
.
├─ docker-compose.yml
├─ prometheus.yml
├─ loki-config.yaml
├─ tempo.yaml
├─ grafana/
│  └─ provisioning/
│     └─ datasources/
│        └─ datasources.yml
├─ otel-collector/
│  └─ config.yaml
└─ app/
   ├─ main.py
   └─ requirements.txt
```

## Notes
- This repo uses **Prometheus** locally (lighter). To mirror **Mimir**, point Grafana to Mimir's /prometheus endpoint or set up `remote_write` in Prometheus.
- The app exports metrics at `/metrics`, traces/logs via **OTLP** to the Collector, which forwards **traces → Tempo** and **logs → Loki**.

## License
MIT
