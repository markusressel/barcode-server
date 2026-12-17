# Server API

barcode-server listens on `127.0.0.1:9654` by default (options `server.host` and `server.port`). It serves:

| Path | Method | What |
|---|---|---|
| `/` | `GET`, as a websocket | The events of all scans, see [Websocket](#websocket) |
| `/devices` | `GET` | The scanners barcode-server reads, see [Devices](#devices) |

Other answers:

- `400 Bad Request` for a plain `GET /` without a websocket upgrade.
- `404 Not Found` for any other path, `GET /foo` for example, and `405 Method Not Allowed` for another method on one
  of the paths above, `POST /devices` for example. These answers need neither a token nor a `Client-ID`.

There is no TLS: the addresses start with `http://` and `ws://`. For TLS, put a reverse proxy in front of it that
passes on the websocket and the headers below.

## Parameters

Every request names its client, and shows a token if one is configured. Both can be a header or a query parameter of
the same name; the header wins if a request has both. Header names may be written in any case, query parameter
names only as shown.

`X-Auth-Token`
:   The token of the option `server.api_token`. Only needed if that is set. A missing or wrong token gets `401
    Unauthorized`.

`Client-ID`
:   A name the client chooses: a UUID, a host name, `kitchen-display`. Required on every request, also on
    `/devices`; without it the answer is `400 Bad Request`. barcode-server ignores upper and lower case and spaces
    around it: `Kitchen` and `kitchen` are the same client. While a websocket with an ID is connected, every other
    request with the same ID gets `400 Bad Request`.

`Drop-Event-Queue`
:   Websocket only, optional. If it is there, with any value or none, barcode-server drops the events that waited for
    this `Client-ID` before it sends new ones.

### Authorization

A token in a header:

```shell
curl -H "X-Auth-Token: EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex" -H "Client-ID: curl" \
  http://127.0.0.1:9654/devices
```

The same as query parameters:

```shell
curl "http://127.0.0.1:9654/devices?X-Auth-Token=EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex&Client-ID=curl"
```

A token in the query ends up in the logs of proxies and in the shell history; prefer the header where the client can
set one.

## Websocket

A websocket connection to `/` receives every scan as an event. barcode-server sends each event as a binary message:
the [event](#events) as JSON in UTF-8, one event per message.

barcode-server keeps a queue for each `Client-ID`, also while the client is disconnected. A client that connects again
with the same ID first receives the events it missed, oldest first, unless they are older than the option
`drop_event_queue_after` or the client sends `Drop-Event-Queue`. See
[Receive scans over a websocket](../guides/websocket.md) for an example.

The client can send text messages too:

- `close`: barcode-server closes the connection.
- Any other text: barcode-server answers with a text message, the same text and `/answer`: `ping` gets
  `ping/answer`. The events are binary messages, so a client tells the two apart by the type of the message.

barcode-server sends a websocket ping when the client has sent nothing for 20 seconds, and closes the connection if
no pong comes back within 10 seconds. Websocket libraries answer pings on their own. So a connection that broke
without being closed, after a network failure for example, is closed after 30 seconds at most, and its `Client-ID`
can connect again. Events sent into such a connection before it is closed count as delivered and are lost.

If the connection closes while an event is being sent, that event stays first in the queue and is sent again when the
client reconnects. The client may then receive it twice: the `id` of the event is the same both times.

## Devices

`GET /devices` lists the scanners barcode-server found at its last search (it searches once a second), as JSON:

```shell
curl -H "Client-ID: curl" http://127.0.0.1:9654/devices
```

```json
[{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":"ffff","productId":"0035"}]
```

Each scanner has the fields of `device` in an [event](#events). The barcodes themselves only come as events.

## Events

An event is one scan:

```json
{
  "id": "33cb5677-3d0b-4faf-9dc4-d19a8ee7d8a1",
  "serverId": "cash-register-1",
  "date": "2026-12-17T10:00:00.123456",
  "device": {
    "name": "BARCODE SCANNER BARCODE SCANNER",
    "path": "/dev/input/event3",
    "vendorId": "ffff",
    "productId": "0035"
  },
  "barcode": "4250168519463"
}
```

`id`
:   A random UUID of this event. Every receiver gets the same ID for the same scan, also when a delivery is retried, so
    a receiver can recognize an event it already has.

`serverId`
:   The option `id` of the barcode-server: a random UUID, new at each start, unless it is set.

`date`
:   The time of the scan in the local time of the barcode-server's computer, as ISO 8601 without a time zone. The
    microseconds are left out when they are 0. A
    receiver can't tell the zone from it: run barcode-server's computer, or its container, in a zone the receiver
    knows, UTC for example.

`device.name`, `device.path`
:   The name of the scanner and its input device. When `device_paths` names the scanner, the path is the one written
    there, a link like `/dev/input/barcode_scanner` for example, also when a pattern of `devices` matches its name
    too.

`device.vendorId`, `device.productId`
:   The USB vendor and product IDs of the scanner, as four hexadecimal digits in lower case: `"0035"` is the product
    ID 0x35. Versions up to 2.5.1 wrote a space in front and left out the first zero (`" 035"`, `" ffff"`); a receiver
    that reads them as hexadecimal numbers (`int("0035", 16)` is 53 in Python) works with both.

`barcode`
:   The text the scanner typed, without the Enter at its end, as described in [Scanner input](input.md).

The [HTTP requests](../guides/http.md) and [MQTT messages](../guides/mqtt.md) carry the same JSON.
