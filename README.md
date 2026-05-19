# Shelly Prometheus Exporter

Prometheus exporter for Shelly Gen2 Plus/Pro PM devices.

Current scope:
- Scrape Shelly Gen2 RPC endpoints over HTTP (`/rpc/Shelly.GetDeviceInfo`, `/rpc/Shelly.GetStatus`)
- Export PM metrics from `switch:<id>` components
- Support optional HTTP digest authentication (`admin` user), both global and per-target

## Metrics

Core target metrics:
- `shelly_scrape_success{target}`
- `shelly_scrape_duration_seconds{target}`
- `shelly_device_info{target,device_id,model,app,firmware_version,generation}`

Per-switch PM metrics:
- `shelly_switch_output{target,switch_id}`
- `shelly_switch_active_power_watts{target,switch_id}`
- `shelly_switch_voltage_volts{target,switch_id}`
- `shelly_switch_current_amperes{target,switch_id}`
- `shelly_switch_frequency_hz{target,switch_id}`
- `shelly_switch_power_factor_ratio{target,switch_id}`
- `shelly_switch_energy_joules_total{target,switch_id}`
- `shelly_switch_returned_energy_joules_total{target,switch_id}`
- `shelly_switch_temperature_celsius{target,switch_id}`

Notes on metric conventions:
- Energy totals are exposed as counters in base unit joules (converted from Shelly Wh counters).
- Instantaneous values (power, voltage, current, frequency, power factor, temperature) are gauges.

### Why joules and how to convert

Prometheus naming guidelines recommend base SI units. For energy that means joules,
so this exporter keeps canonical cumulative energy as:

- `shelly_switch_energy_joules_total`
- `shelly_switch_returned_energy_joules_total`

This keeps units unambiguous and aligns with common exporter conventions.

If you prefer Wh or kWh in dashboards, convert in PromQL:

- Wh: `shelly_switch_energy_joules_total / 3600`
- kWh: `shelly_switch_energy_joules_total / 3600000`
- Returned Wh: `shelly_switch_returned_energy_joules_total / 3600`
- Returned kWh: `shelly_switch_returned_energy_joules_total / 3600000`

Power can be derived from energy counters when needed:

- W over 5m: `rate(shelly_switch_energy_joules_total[5m])`

## Configuration

Environment variables:
- `SHELLY_TARGETS` (required): comma-separated list, example `192.168.1.20,192.168.1.21`
- `SHELLY_TIMEOUT_SECONDS` (optional, default `5`)
- `SHELLY_USERNAME` (optional, global fallback digest auth username)
- `SHELLY_PASSWORD` (optional, global fallback digest auth password)
- `SHELLY_TARGET_CREDENTIALS_JSON` (optional, per-target digest auth overrides)

Example `SHELLY_TARGET_CREDENTIALS_JSON`:

```json
{
  "192.168.1.20": { "username": "admin", "password": "pw-one" },
  "192.168.1.21": { "username": "admin", "password": "pw-two" }
}
```

Credential precedence:
1. If target exists in `SHELLY_TARGET_CREDENTIALS_JSON`, use those credentials.
2. Otherwise use global `SHELLY_USERNAME` and `SHELLY_PASSWORD`.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

export SHELLY_TARGETS=192.168.1.20,192.168.1.21
# export SHELLY_USERNAME=admin
# export SHELLY_PASSWORD=your-default-password
# export SHELLY_TARGET_CREDENTIALS_JSON='{"192.168.1.20":{"username":"admin","password":"pw-one"},"192.168.1.21":{"username":"admin","password":"pw-two"}}'

uvicorn main:app --host 0.0.0.0 --port 9784 --reload
```

Endpoints:
- `GET /healthz`
- `GET /metrics`

## Docker

Build:

```bash
docker build -t shelly-prometheus-exporter:latest .
```

Run:

```bash
docker run --rm -p 9784:9784 \
  -e SHELLY_TARGETS=192.168.1.20,192.168.1.21 \
  -e SHELLY_USERNAME=admin \
  -e SHELLY_PASSWORD=your-default-password \
  -e SHELLY_TARGET_CREDENTIALS_JSON='{"192.168.1.20":{"username":"admin","password":"pw-one"}}' \
  shelly-prometheus-exporter:latest
```

## CI/CD

- CI workflow: `.github/workflows/ci.yml`
- Docker publish workflow: `.github/workflows/docker-publish.yml`
- Helm publish workflow: `.github/workflows/helm-publish.yml`

Behavior:
- Push/PR runs syntax checks and tests.
- Push to `main` publishes Docker image tags to GHCR.
- Tag `v*` publishes Docker release tags and uploads Helm chart package to GitHub Release assets.

## Helm Chart

Chart location: `helm/shelly-prometheus-exporter`

Local package:

```bash
helm package ./helm/shelly-prometheus-exporter
```

## Flux Example

See `helm/FLUX-EXAMPLE.yaml`.

Because Helm packaging is release-asset based, Flux example uses `GitRepository` + chart path.

## Release flow

1. Ensure `helm/shelly-prometheus-exporter/Chart.yaml` has target version (for example `1.0.1`).
2. Commit and push to `main`.
3. Create and push release tag:

```bash
git tag -a v1.0.1 -m "Release v1.0.1"
git push origin v1.0.1
```

After tag push:
- Docker image: `ghcr.io/<owner>/shelly-prometheus-exporter:v1.0.1`
- Helm chart asset attached to GitHub Release: `shelly-prometheus-exporter-1.0.1.tgz`

## Prometheus scrape config example

```yaml
scrape_configs:
  - job_name: shelly_exporter
    static_configs:
      - targets:
          - shelly-prometheus-exporter.monitoring.svc.cluster.local:9784
```

## References

- Shelly Gen2 RPC Protocol: https://shelly-api-docs.shelly.cloud/gen2/General/RPCProtocol
- Shelly `Switch` component: https://shelly-api-docs.shelly.cloud/gen2/ComponentsAndServices/Switch
- Shelly `Shelly.GetStatus` / `Shelly.GetDeviceInfo`: https://shelly-api-docs.shelly.cloud/gen2/ComponentsAndServices/Shelly
- Prometheus exporter best practices: https://prometheus.io/docs/instrumenting/writing_exporters/
