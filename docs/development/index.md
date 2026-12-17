# Development

barcode-server is written in Python and uses [Poetry](https://python-poetry.org/). The rules for changes, for this
documentation too, are in [AGENTS.md](https://github.com/markusressel/barcode-server/blob/master/AGENTS.md).

## Build and test

```shell
git clone https://github.com/markusressel/barcode-server.git
cd barcode-server
poetry install --extras test
poetry run pytest
```

!!! warning "The example configuration sends scans to a public test API"
    `poetry run barcode-server run` starts barcode-server from the checkout. Started in the checkout's folder, it reads
    the checkout's `barcode_server.yaml`, an example of every option: it sends every scan by HTTP to a public test
    API, and to an MQTT broker that doesn't exist. It also sets `server.api_token`, so clients need that token, and
    `log_level: DEBUG`. Edit it before the first start: `devices` to match your scanner, and remove the `http` and
    `mqtt` sections.

The user needs to read the scanner, see [Install](../getting-started/install.md#allow-it-to-read-the-scanners).

`just docker-latest` builds the Docker image as `markusressel/barcode-server:latest`.

## The documentation

The site is built with [Zensical](https://zensical.org) from the folder `docs/`:

```shell
just docs        # builds into site/; a broken link or anchor fails
just docs-serve  # serves it on http://localhost:8001, rebuilt on changes
```

Both need [just](https://just.systems/) and [uv](https://docs.astral.sh/uv/), which fetches the pinned version of
Zensical. `make docs` works too: the Makefile passes every target on to just.
