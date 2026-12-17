<h1 align="center">
  <img src="docs/images/logo.svg" width="144" height="144" alt="The logo of barcode-server: a barcode crossed by the red line of a scanner">
  <br>
  barcode-server
</h1>
<h4 align="center">A daemon that reads barcodes from USB barcode scanners and passes them on over a websocket, HTTP requests or MQTT.</h4>

<div align="center">

[![Programming Language](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)]()
[![Latest Release](https://img.shields.io/github/release/markusressel/barcode-server.svg)](https://github.com/markusressel/barcode-server/releases)
[![PyPI](https://img.shields.io/pypi/v/barcode-server)](https://pypi.org/project/barcode-server/)
[![Docker Hub](https://img.shields.io/docker/v/markusressel/barcode-server?label=Docker%20Hub&sort=semver)](https://hub.docker.com/r/markusressel/barcode-server)
[![Documentation](https://img.shields.io/badge/docs-online-b3261e)](https://markusressel.github.io/barcode-server/)
[![License](https://img.shields.io/badge/license-AGPLv3-blue.svg)](/LICENSE)

</div>

<p align="center">
  <a href="https://markusressel.github.io/barcode-server/"><b>Documentation</b></a> ·
  <a href="https://markusressel.github.io/barcode-server/getting-started/install/"><b>Install</b></a> ·
  <a href="https://markusressel.github.io/barcode-server/getting-started/first-steps/"><b>First steps</b></a> ·
  <a href="https://github.com/markusressel/barcode-server/releases"><b>Releases</b></a>
</p>

<div align="center">

[![A recording of barcode-server reading scans, play it on asciinema.org](docs/images/asciicast.svg)](https://asciinema.org/a/366004)

</div>

Most USB barcode scanners act like a keyboard: they type the barcode wherever the cursor is. barcode-server takes the
scanners of a Linux computer for itself and hands every scan to other programs, as JSON.

## Features

- Finds scanners by their name or their path, also scanners plugged in while it runs
- Takes the scanners for itself, so scans aren't typed into the terminal or the window that has the focus
- Passes every scan on over a websocket, as an HTTP request and to an MQTT broker, in any combination
- Keeps the scans that couldn't be delivered and tries again; a websocket client that reconnects gets the ones it
  missed
- Lists the scanners it reads, and has metrics for Prometheus

## Installation

With pip, into a virtual environment of its own (Python 3.13 or newer):

```shell
python -m venv ~/.local/share/barcode-server/venv
~/.local/share/barcode-server/venv/bin/pip install barcode-server
```

Or with Docker, from the image
[`markusressel/barcode-server`](https://hub.docker.com/r/markusressel/barcode-server), see
[Run it in Docker](https://markusressel.github.io/barcode-server/guides/docker/).

The user that runs barcode-server needs to read the input devices, usually by being in the group `input`. See
[Install](https://markusressel.github.io/barcode-server/getting-started/install/).

## Quick start

Tell barcode-server which scanners to read, in `~/.config/barcode_server.yaml`:

```yaml
barcode_server:
  devices:
    - ".*Barcode.*"
```

Start it, and connect to its websocket from a second terminal, here with
[websocat](https://github.com/vi/websocat):

```shell
barcode-server run
websocat "ws://127.0.0.1:9654/?Client-ID=quick-start"
```

Every scan arrives as JSON:

```json
{"id":"0b0e5bd4-3f6c-4bb5-a0de-5c6f2e9e6d51","serverId":"6c1f1c8e-5d2a-4d5e-9a62-1f2b1a7e9c40","date":"2026-12-17T10:00:12.734101","device":{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":" ffff","productId":" 035"},"barcode":"4250168519463"}
```

## Documentation

- [Install](https://markusressel.github.io/barcode-server/getting-started/install/) and
  [First steps](https://markusressel.github.io/barcode-server/getting-started/first-steps/)
- [How it works](https://markusressel.github.io/barcode-server/how-it-works/)
- [Configuration](https://markusressel.github.io/barcode-server/configuration/)
- Guides: [Run it as a service](https://markusressel.github.io/barcode-server/guides/service/),
  [Run it in Docker](https://markusressel.github.io/barcode-server/guides/docker/),
  [Receive scans over a websocket](https://markusressel.github.io/barcode-server/guides/websocket/),
  [Push scans with HTTP requests](https://markusressel.github.io/barcode-server/guides/http/),
  [Publish scans to MQTT](https://markusressel.github.io/barcode-server/guides/mqtt/),
  [Keep a scanner from typing elsewhere](https://markusressel.github.io/barcode-server/guides/exclusive-access/),
  [Monitor it with Prometheus](https://markusressel.github.io/barcode-server/guides/prometheus/)
- Reference: [Commands](https://markusressel.github.io/barcode-server/reference/cli/),
  [Server API](https://markusressel.github.io/barcode-server/reference/api/),
  [Scanner input](https://markusressel.github.io/barcode-server/reference/input/),
  [Metrics](https://markusressel.github.io/barcode-server/reference/metrics/)
- [Development](https://markusressel.github.io/barcode-server/development/)

## Contributing

GitHub is for social coding: if you want to write code, I encourage contributions through pull requests from forks of
this repository. Create GitHub tickets for bugs and new features and comment on the ones that you are interested in.

## License

```text
barcode-server
Copyright (C) 2019  Markus Ressel

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published
by the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
```
