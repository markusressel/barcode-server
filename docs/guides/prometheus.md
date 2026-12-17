# Monitor it with Prometheus

This guide lets Prometheus collect barcode-server's metrics, and shows what to watch: whether the scanners are there,
whether scans arrive, and whether the deliveries keep up.

## Collect the metrics

barcode-server serves its [metrics](../reference/metrics.md) on port `8000` (option `stats.port`), at
`http://<host>:8000/metrics`. Check that they are there:

```shell
curl -s http://127.0.0.1:8000/metrics | grep -E '^(devices_count|scan_count|websocket_client_count)'
```

```text
websocket_client_count 1.0
devices_count 1.0
scan_count 42.0
```

Add barcode-server to the scrape configuration of Prometheus, `prometheus.yml`, here for a barcode-server on the host
`kitchen-pi`:

```yaml
scrape_configs:
  - job_name: barcode-server
    static_configs:
      - targets: ["kitchen-pi:8000"]
```

!!! note "The port is open on every network interface"
    The metrics port listens on all interfaces, whatever `server.host` says, has no token, and can't be turned off.
    The metrics contain no barcodes, but they show how many scans there were. Close the port in the firewall if the
    network isn't yours. In Docker, publish it (`-p 8000:8000`) for a Prometheus outside the container.

## What to watch

The scanner is gone: `devices_count` drops below the number of scanners you have.

```promql
devices_count < 1
```

Scans per hour; `scan_count` starts at 0 at every start of barcode-server, and `increase()` handles that:

```promql
increase(scan_count[1h])
```

An HTTP URL or MQTT broker that fails: `notifier_processing_seconds_count` counts every attempt to deliver an event,
failed ones included. When all is well, the HTTP URL and the MQTT broker get one attempt per scan, so more attempts
than scans are retries. With the default `retry_interval` of two seconds, a receiver that keeps failing makes about
30 attempts a minute:

```promql
increase(notifier_processing_seconds_count{type=~"http|mqtt"}[10m]) > increase(scan_count[10m]) + 5
```

The websocket clients don't fit this rule: their attempts add up over all connected clients. A web server that hangs
until the timeout makes one attempt in five minutes, so it shows in the time a delivery takes instead.

The time a delivery takes, on average, per kind of receiver:

```promql
rate(notifier_processing_seconds_sum[5m]) / rate(notifier_processing_seconds_count[5m])
```
