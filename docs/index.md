# barcode-server

barcode-server is a daemon for Linux that reads barcodes from USB barcode scanners and passes each one on to other
programs: over a websocket, as an HTTP request, or as an MQTT message.

Most USB barcode scanners act like a keyboard: they "type" the barcode and press Enter. That is handy in a text field,
but a server, a script on a Raspberry Pi or a home automation system has no text field to type into. barcode-server
takes the keystrokes of the scanner for itself, turns them back into the barcode, and hands it to whoever wants it.

## An example

A scanner whose name contains "Barcode" is plugged into the computer. This configuration file,
`~/.config/barcode_server.yaml`, tells barcode-server to read it:

```yaml
barcode_server:
  devices:
    - ".*Barcode.*"
```

After `barcode-server run`, a program connects to the websocket at `ws://127.0.0.1:9654/` and names itself with a
`Client-ID`. When someone scans the EAN barcode of a bar of chocolate, the program receives this event:

```json
{
  "id": "33cb5677-3d0b-4faf-9dc4-d19a8ee7d8a1",
  "serverId": "6c1f1c8e-5d2a-4d5e-9a62-1f2b1a7e9c40",
  "date": "2026-12-17T10:00:00.123456",
  "device": {
    "name": "BARCODE SCANNER BARCODE SCANNER",
    "path": "/dev/input/event3",
    "vendorId": " ffff",
    "productId": " 035"
  },
  "barcode": "4250168519463"
}
```

`barcode` is what the scanner read; the rest says when and with which scanner. The same event can also go out as an
HTTP request to a URL of your choice, or to a topic of an MQTT broker.

## What it does

- It finds scanners by their name or by their path in `/dev/input`, also scanners plugged in while it runs.
- It takes the scanner for itself, so the barcode isn't also typed into the terminal or the program that has the focus.
- It passes every scan on over a [websocket](guides/websocket.md), as an [HTTP request](guides/http.md) and to an
  [MQTT broker](guides/mqtt.md), in any combination.
- It keeps events that could not be delivered and tries again. A websocket client that reconnects gets the events it
  missed.
- It lists the scanners it reads on the [server API](reference/api.md#devices), and has [metrics](reference/metrics.md)
  for Prometheus.

Next: [install it](getting-started/install.md), or read [how it works](how-it-works.md).
