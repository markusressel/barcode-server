# Configuration

barcode-server reads its configuration from a YAML file, a TOML file or environment variables, in any combination.
Only one thing is required: which scanners to read. Everything else has a default.

A complete example, with every option:

```yaml
barcode_server:
  log_level: INFO
  id: cash-register-1

  server:
    host: "127.0.0.1"
    port: 9654
    api_token: "EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex"

  drop_event_queue_after: 2h
  retry_interval: 2s

  http:
    url: "https://shop.example.com/api/barcode"
    method: POST
    headers:
      - "Content-Type: application/json"

  mqtt:
    host: "mqtt.example.com"
    port: 1883
    client_id: "barcode-server"
    topic: "barcode-server/barcode"
    user: "myuser"
    password: "mypassword"
    qos: 2
    retain: false

  devices:
    - ".*Barcode.*"
  device_paths:
    - "/dev/input/barcode_scanner"

  stats:
    port: 8000
```

## Where it looks

The file is named `barcode_server.yaml` (or `barcode_server.yml`), or `barcode_server.toml` (or `barcode_server.tml`). barcode-server looks for
it in these folders and takes the first one it finds:

1. the current folder, the one barcode-server was started in (its working directory),
2. `~/.config/`,
3. your home folder `~`.

In a folder with both, `barcode_server.yaml` wins over `barcode_server.yml`. It looks for a YAML file and a TOML file
separately, so it may read one of each. An option set in both takes the
value of the YAML file. The [Docker image](../guides/docker.md) starts in `/app`, so its file is
`/app/barcode_server.yaml`.

Every option sits under `barcode_server`, also in TOML:

```toml
[barcode_server]
devices = [".*Barcode.*"]

[barcode_server.server]
port = 9654
```

`barcode-server config` shows the configuration barcode-server ends up with, see [Commands](../reference/cli.md).
A changed file takes effect at the next start. An invalid value, such as a port of `70000`, stops barcode-server at the
start with an error that names the option.

## Environment variables

Each option is also an environment variable: its path in the file, joined with `_`, in upper case.
`barcode_server.server.port` is `BARCODE_SERVER_SERVER_PORT`, `barcode_server.mqtt.host` is
`BARCODE_SERVER_MQTT_HOST`. A list is written with commas between its items, without spaces after them (a space would become part of the next
item). So an item can't contain a comma there (a pattern of `devices`, a header of `http.headers`):

```shell
BARCODE_SERVER_DEVICES='.*Barcode.*,.*Scanner.*' barcode-server run
```

An environment variable wins over both files.

## Which scanners it reads

At least one of the two options is required; barcode-server doesn't start without one. It reads every device that
matches either of them, each device once: a scanner found by its name and by a link in `device_paths` is read by
the path in `device_paths`.

`devices`
:   A list of regular expressions ([Python syntax](https://docs.python.org/3/library/re.html#regular-expression-syntax)),
    matched against the names of the input devices, upper and lower case alike. A pattern has to match from the start
    of the name, so `.*Barcode.*` finds "BARCODE SCANNER BARCODE SCANNER" anywhere in the name, and `Barcode` finds it
    only at the start. [First steps](../getting-started/first-steps.md#find-the-name-of-the-scanner) shows how to find
    the name. Default: none.

    ```yaml
    devices:
      - ".*Barcode.*"
      - "^Honeywell"
    ```


`device_paths`
:   A list of paths of input devices, for scanners whose name isn't distinctive, such as "USB Keyboard". Paths like
    `/dev/input/event3` can change from one boot to the next; a fixed name, such as a link that a udev rule creates,
    stays the same (see [Keep a scanner from typing elsewhere](../guides/exclusive-access.md#a-udev-rule)). A path that
    doesn't exist is skipped with a warning in the log, every second, until it exists. Default: none.

    ```yaml
    device_paths:
      - "/dev/input/barcode_scanner"
    ```

## The server

`server.host`
:   The address the [server API](../reference/api.md) listens on. `127.0.0.1`, the default, accepts connections from
    this computer only; `0.0.0.0` accepts them on every network interface. In Docker, see
    [Run it in Docker](../guides/docker.md#reach-it-from-outside-the-container).

`server.port`
:   The port of the server API, from 1 to 65535. Default: `9654`.

`server.api_token`
:   A token that every request and websocket client has to show, see
    [Authorization](../reference/api.md#authorization). Default: none, so no token is needed. Make up a long random
    one, for example with `openssl rand -hex 32`; the token of the examples on this site is public.

!!! warning "Without a token, everyone who reaches the port receives the scans"
    The server API has no other access control, and it has no TLS. Set a token before you set `server.host` to
    anything but `127.0.0.1`, and keep the port in a network you trust: the token travels in plain text.

## Delivery

Every receiver has a queue of its own, see [How it works](../how-it-works.md#passing-the-events-on).

`retry_interval`
:   How long to wait after a failed delivery before the same event is tried again. Default: `2s`.

`drop_event_queue_after`
:   How old an event may be, counted from the scan, before it is dropped instead of delivered. barcode-server checks
    this when the event's turn comes in its queue and whenever a new event is added to the queue, so the queue of a
    websocket client that doesn't come back holds the events of this time span at most. Default: `2h`.

Both are durations: a number with a unit, such as `90s`, `5m`, `1h30m`, `2h` or `1d`, or a time such as `2:00:00`.
A number without a unit is an error.

## HTTP requests

Set `http.url` to send every event as an HTTP request. The [guide](../guides/http.md) shows what arrives.

`http.url`
:   The URL to send the events to. Default: none, so no requests are sent.

`http.method`
:   The method of the request: `GET`, `POST`, `PUT` or `PATCH`, in upper case. Default: `POST`.

`http.headers`
:   A list of headers to send with each request, each as `Name: value`. An item without a name before a `:`
    is an invalid value. `barcode-server config` shows the list as `_REDACTED_`, because headers often carry a token.
    Default: none.

    ```yaml
    headers:
      - "Content-Type: application/json"
      - "Authorization: Bearer 0123456789abcdef"
    ```

## MQTT

Set `mqtt.host` to publish every event to an MQTT broker. The [guide](../guides/mqtt.md) shows what arrives.

`mqtt.host`
:   The host name or address of the broker. Default: none, so nothing is published.

`mqtt.port`
:   The port of the broker, from 1 to 65535. Default: `1883`.

`mqtt.client_id`
:   The client ID barcode-server gives the broker. Several barcode-servers on one broker need different IDs. Default:
    `barcode-server`.

`mqtt.user`, `mqtt.password`
:   The user name and password for the broker. Default: none, so barcode-server connects without them.

`mqtt.topic`
:   The topic the events are published to. Default: `barcode-server/barcode`.

`mqtt.qos`
:   The MQTT quality of service of the messages: `0` (at most once), `1` (at least once) or `2` (exactly once).
    Any other number is an invalid value. Default: `2`.

`mqtt.retain`
:   Whether the broker keeps the last event of the topic and hands it to clients that subscribe later.
    `true`, `yes`, `y`, `t` and `1` turn it on, `false`, `no`, `n`, `f` and `0` off. Default: `false`.

## Other options

`id`
:   The name of this barcode-server, sent with every event as `serverId`. Use letters, digits and `. _ - + / #`;
    any other character is an invalid value. Default: a random UUID, a new one at each start; set it if a receiver
    needs to tell barcode-servers apart.

`log_level`
:   How much barcode-server logs: `DEBUG`, `INFO`, `WARNING` (or `WARN`), `ERROR` or `CRITICAL` (or `FATAL`), upper
    or lower case. `DEBUG` also logs the websocket clients that connect and leave, and every delivery of an HTTP
    request or MQTT message. Default: `INFO`.

`stats.port`
:   The port of the [metrics](../reference/metrics.md) for Prometheus. They are served on every network interface
    and can't be turned off. Default: `8000`.
