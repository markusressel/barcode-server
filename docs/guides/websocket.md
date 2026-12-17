# Receive scans over a websocket

This guide connects a program to barcode-server's websocket, so that it receives every scan, also the ones that
happened while it was disconnected.

## Pick a Client-ID

A program names itself with a `Client-ID`, any text of its choice: `kitchen-display`, or a UUID that the program
stores. barcode-server keeps the events of that ID while the program is away, so:

- Use the same ID every time the program connects. An ID that changes at each start leaves the queue of the old one
  behind. barcode-server keeps adding every new event to it, in memory, and drops the events in it once they are older
  than [`drop_event_queue_after`](../configuration/index.md#delivery), two hours by default.
- Give each program its own ID. While one connection with an ID is open, barcode-server rejects a second one with
  `400 Bad Request`, and also a request to `/devices` with that ID: use another ID for those.

barcode-server ignores upper and lower case and spaces around the ID: `Kitchen-Display` and ` kitchen-display` are
the same. Only a websocket connection creates a queue; a request to `/devices` doesn't.

## Connect

The websocket is at `/` of the server, `ws://127.0.0.1:9654/` by default. That address accepts connections from the
same computer only; [`server.host`](../configuration/index.md#the-server) opens it to the network, and the warning
there says why it then needs a token.

The ID goes into a header or a query parameter named `Client-ID`. If a token is configured, it goes into
`X-Auth-Token`. With [websocat](https://github.com/vi/websocat), whose `-H` options come after the address:

```shell
websocat ws://127.0.0.1:9654/ \
  -H "Client-ID: kitchen-display" -H "X-Auth-Token: EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex"
```

Each scan arrives as one message, the [event](../reference/api.md#events) as JSON:

```json
{"id":"0b0e5bd4-3f6c-4bb5-a0de-5c6f2e9e6d51","serverId":"kitchen","date":"2026-12-17T10:00:12.734101","device":{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":" ffff","productId":" 035"},"barcode":"4250168519463"}
```

The messages are binary websocket messages that contain UTF-8 text. Python's `json.loads()` takes them as they are.
In a browser, set `socket.binaryType = "arraybuffer"` and decode `event.data` with `new TextDecoder().decode()`
before `JSON.parse()`.

barcode-server sends nothing else on its own, except a websocket ping when the client has been silent for 20
seconds; websocat and websocket libraries answer it on their own. If the client sends text, barcode-server answers
with text, see [Websocket](../reference/api.md#websocket); the events are the binary messages.

## A program that reconnects

A Python program with the library [websockets](https://websockets.readthedocs.io/), version 14 or newer, that prints
every barcode and connects again whenever the connection fails:

```python
import asyncio
import json

import websockets

URL = "ws://127.0.0.1:9654/"
HEADERS = {
    "Client-ID": "kitchen-display",
    "X-Auth-Token": "EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex",
}


async def main():
    while True:
        try:
            async with websockets.connect(URL, additional_headers=HEADERS) as websocket:
                async for message in websocket:
                    event = json.loads(message)
                    print(event["barcode"])
        except (OSError, websockets.ConnectionClosed, websockets.InvalidStatus) as error:
            print("connecting again in 5 seconds:", error)
        await asyncio.sleep(5)


asyncio.run(main())
```

Stop the program, scan a barcode, and start it again: it receives the scan it missed first.

The program also waits and tries again on `400 Bad Request`. barcode-server doesn't notice at once that a connection
broke without being closed, after a network failure for example, and until it does, it rejects the new connection of
the same ID. Its pings find such a connection within 30 seconds, see [Websocket](../reference/api.md#websocket).

## The events it missed

barcode-server starts to keep events for an ID when that ID connects for the first time. Scans before that aren't
kept.

After a reconnect, the missed events arrive first. barcode-server drops the ones older than
[`drop_event_queue_after`](../configuration/index.md#delivery), two hours by default. A program that only wants new
scans adds `Drop-Event-Queue` when it connects; the queue of its ID is emptied first:

```shell
websocat ws://127.0.0.1:9654/ -H "Client-ID: kitchen-display" -H "Drop-Event-Queue: true"
```

The value doesn't matter, the name is enough: `Drop-Event-Queue: false` empties the queue too. All events are lost
when barcode-server itself restarts: the queues are
kept in memory only.

## Recognize an event twice

An event can arrive twice: when the connection closes while barcode-server sends an event, it sends that event again
after the reconnect. The `id` of an event is the same in every delivery, so a program that has to be sure not to count
a scan twice keeps the IDs it has seen. A scan of the same barcode twice is two events with different IDs.
