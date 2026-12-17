# How it works

## A scanner is a keyboard

A USB barcode scanner in its usual mode is a keyboard to the computer. When it reads a barcode, it sends the keys of
its characters, one after the other, and then Enter. Linux makes every keyboard an input device,
`/dev/input/event3` for example, and the program that has the focus receives the keys.

barcode-server opens the input devices of the scanners itself and reads the keys there.

## Finding the scanners

Once a second, barcode-server looks through the input devices it may read. A device is a scanner to it if

- its name matches one of the patterns of `devices` in the configuration, for example `.*Barcode.*` for a device named
  "BARCODE SCANNER BARCODE SCANNER", or
- its path is in `device_paths`, for example `/dev/input/barcode_scanner`.

A scanner it hasn't read yet gets a reader. So a scanner plugged in while barcode-server runs is read within a second,
and one that was unplugged and plugged in again is read again.

## Taking the scanner

The reader grabs the device: from then on, barcode-server is the only program that receives its keys. The barcode is
no longer typed into the terminal or the window that has the focus. Without that, a scan would land wherever the
cursor happens to be. If grabbing isn't enough, see
[Keep a scanner from typing elsewhere](guides/exclusive-access.md).

## From keys to a barcode

The reader turns the keys back into characters, as a keyboard with the US layout would type them: ++shift+1++ is `!`,
for example. Enter ends the barcode. So the scanner has to be set to the US layout, or some characters come out wrong;
the [scanner input](reference/input.md) lists the keys it knows.

Every barcode becomes an event: the barcode, the time of the scan, the scanner it came from, and the ID of this
barcode-server (the option `id`), so that a receiver can tell several barcode-servers apart.

## Passing the events on

barcode-server passes each event on to every receiver:

- every program connected to its [websocket](guides/websocket.md),
- the URL of the [HTTP requests](guides/http.md), if one is configured,
- the [MQTT broker](guides/mqtt.md), if one is configured.

Each receiver has a queue of its own. Its events go out one at a time, in the order of the scans. If one can't be
delivered (the web server answers with an error, the broker is down), barcode-server waits a moment and tries the same
event again, and the events behind it wait. An event that is still undelivered after a while (two hours by default) is
dropped when its turn comes. The [configuration](configuration/index.md#delivery) sets both times.

A websocket client names itself with a `Client-ID`. barcode-server keeps the queue of that ID when the client
disconnects, and keeps adding new events to it. When a client with the same ID connects again, it receives the events
it missed, unless they have been dropped meanwhile or the client asks to drop them
([`Drop-Event-Queue`](reference/api.md#parameters)). The queues are kept in memory: a restart of barcode-server empties
them.

## The server

barcode-server listens on `127.0.0.1`, port `9654`, by default. The port serves the websocket and a list of the
scanners it reads, the [server API](reference/api.md). A client may have to show a token first, if one is
configured.

A second port, `8000` by default, has [metrics](reference/metrics.md) for Prometheus: counts and times, no barcodes.
It listens on every network interface.
