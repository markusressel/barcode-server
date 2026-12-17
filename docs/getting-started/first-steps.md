# First steps

This page gets barcode-server to read a scanner and shows the scans in a terminal. It assumes barcode-server is
[installed](install.md) and its user may read the input devices.

## Find the name of the scanner

Plug in the scanner. The kernel lists every input device with its name in `/proc/bus/input/devices`:

```shell
grep -A4 '^N: Name' /proc/bus/input/devices
```

Look for the entry that appeared with the scanner, for example:

```text
N: Name="BARCODE SCANNER BARCODE SCANNER"
P: Phys=usb-0000:00:14.0-2/input0
S: Sysfs=/devices/pci0000:00/0000:00:14.0/usb1/1-2/1-2:1.0/0003:FFFF:0035.0004/input/input21
U: Uniq=
H: Handlers=sysrq kbd event3 leds
```

The name is `BARCODE SCANNER BARCODE SCANNER`, and `event3` means the scanner is `/dev/input/event3`. Many scanners
have a name that contains "barcode" or "scanner"; some show up as a plain "USB Keyboard".

## Write the configuration

barcode-server reads the first `barcode_server.yaml` it finds: in the current folder, in `~/.config/` or in your home
folder. Create `~/.config/barcode_server.yaml` with a pattern that matches the name:

```yaml
barcode_server:
  devices:
    - ".*Barcode.*"
```

`.*Barcode.*` is a regular expression: any text, then "Barcode" (upper or lower case), then any text. It
matches `BARCODE SCANNER BARCODE SCANNER`. Instead of a name you can also give the path of the device, see
[Which scanners it reads](../configuration/index.md#which-scanners-it-reads).

## Start it

```shell
barcode-server run
```

It logs the scanners it found. The log calls the option `id` the "Instance ID", a random one unless you set it, and the
[metrics](../reference/metrics.md) the "statistics webserver":

```text
2026-12-17 10:00:00,101 - barcode_server - INFO - === barcode-server ===
2026-12-17 10:00:00,101 - barcode_server - INFO - Instance ID: 6c1f1c8e-5d2a-4d5e-9a62-1f2b1a7e9c40
2026-12-17 10:00:00,102 - barcode_server - INFO - Starting statistics webserver...
2026-12-17 10:00:00,105 - barcode_server.webserver - INFO - Starting webserver on 127.0.0.1:9654 ...
2026-12-17 10:00:00,131 - barcode_server.barcode - INFO - Reading: /dev/input/event3: Name: BARCODE SCANNER BARCODE SCANNER, Vendor: ffff, Product: 0035
```

From now on, the scanner types nowhere else: barcode-server has it to itself. Scan a barcode, and it shows up in the
log:

```text
2026-12-17 10:00:05,417 - barcode_server.barcode - INFO - BARCODE SCANNER BARCODE SCANNER (/dev/input/event3): 4250168519463
```

If no "Reading" line appears, the pattern doesn't match the name, or the user may not read the device: barcode-server
skips the devices it may not read without a message. A new pattern needs a restart of barcode-server, a new group
membership a new login and a restart.

## Receive the scans

The scans are meant for other programs. Leave barcode-server running. The simplest way to see the scans is a websocket
client in a second terminal, here [websocat](https://github.com/vi/websocat). Each client names itself with a `Client-ID` of its choice:

```shell
websocat "ws://127.0.0.1:9654/?Client-ID=first-steps"
```

Scan a barcode again. websocat prints the event as JSON:

```json
{"id":"0b0e5bd4-3f6c-4bb5-a0de-5c6f2e9e6d51","serverId":"6c1f1c8e-5d2a-4d5e-9a62-1f2b1a7e9c40","date":"2026-12-17T10:00:12.734101","device":{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":" ffff","productId":" 035"},"barcode":"4250168519463"}
```

The fields are explained in the [server API](../reference/api.md#events); the space at the start of `vendorId` and
`productId` is explained there too.

Stop barcode-server with ++ctrl+c++.

## Next

- [How it works](../how-it-works.md): what happens between the scan and the event.
- Pass the scans on: [over a websocket](../guides/websocket.md), [with HTTP requests](../guides/http.md) or
  [to MQTT](../guides/mqtt.md).
- Run it [as a service](../guides/service.md) or [in Docker](../guides/docker.md).
- The [configuration](../configuration/index.md): every option.
