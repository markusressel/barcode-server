# Metrics

barcode-server serves metrics for [Prometheus](https://prometheus.io/) on port `8000` (option `stats.port`), on every
network interface, at any path: `http://127.0.0.1:8000/metrics`, for example. See
[Monitor it with Prometheus](../guides/prometheus.md).

| Name | Type | What |
|---|---|---|
| `websocket_client_count` | Gauge | Websocket clients connected now |
| `devices_count` | Gauge | Scanners found at the last search |
| `scan_count` | Gauge | Barcodes read since the start; it only grows |
| `device_detection_processing_seconds` | Summary | Time spent searching for scanners, once a second |
| `rest_endpoint_processing_seconds` | Summary | Time spent answering `/devices`, label `endpoint="devices"` |
| `notifier_processing_seconds` | Summary | Time spent delivering an event, label `type`: `websocket`, `http` or `mqtt` |

A summary has the series `_count`, the number of times, and `_sum`, the seconds in total (and `_created`, the time
it was created). `notifier_processing_seconds`
counts every attempt, also those that failed.

The Prometheus client library adds its usual metrics of the process, such as `process_resident_memory_bytes` and
`python_gc_collections_total`.
