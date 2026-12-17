# Run it in Docker

This guide runs barcode-server from the image `markusressel/barcode-server` and reaches its server API from outside
the container.

## The image

The image is built for `linux/amd64`, `linux/arm64` and `linux/arm/v7`, so it also runs on a Raspberry Pi. Its tags:

- `latest`: the newest state of the `master` branch, rebuilt on every change, also between releases.
- `v2.5.1` and so on: a release. Pin one of these where you need to know what runs.

The container runs `barcode-server run` in `/app`, so it reads its configuration from `/app/barcode_server.yaml`, or
from [environment variables](../configuration/index.md#environment-variables).

## The scanners and their permissions

The container sees only the devices it is given. `--device=/dev/input` gives it all input devices that exist when it
starts.

!!! note "Scanners plugged in later stay invisible"
    The container doesn't see a device that appears after it started: a scanner plugged in later, or plugged in again,
    needs a restart of the container. If scanners come and go, run barcode-server
    [without Docker](../getting-started/install.md#with-pip).

Inside the container, barcode-server runs as the user and group IDs of the variables `PUID` and `PGID`, through
`sudo`. That only works with IDs that exist in the image, and the image has no group `input`. Its default, `1000`,
doesn't exist there: the container ends at once with `sudo: unknown user #1000`.

So set both to `0`. barcode-server then runs as root inside the container, which can read the input devices it was
given:

```shell
-e PUID=0 -e PGID=0
```

!!! warning "barcode-server runs as root in the container"
    It is root only inside the container, but that root can use every device passed with `--device`. Pass only
    `/dev/input`.

## Start it

A configuration file `~/barcode-server/barcode_server.yaml` on the host, with a token of your own instead of the
example (`openssl rand -hex 32` makes one):

```yaml
barcode_server:
  id: kitchen
  server:
    host: "0.0.0.0"
    api_token: "EmUSqjXGfnQwn5wn6CpzJRZgoazMTRbMNgH7CXwkQG7Ph7stex"
  devices:
    - ".*Barcode.*"
```

```shell
docker run -d --name barcode-server \
  --device=/dev/input \
  -e PUID=0 -e PGID=0 \
  -v ~/barcode-server/barcode_server.yaml:/app/barcode_server.yaml:ro \
  -p 9654:9654 \
  --restart unless-stopped \
  markusressel/barcode-server:v2.5.1
```

`docker logs barcode-server` shows the log, with a "Reading" line for every scanner it found.

## Reach it from outside the container

barcode-server listens on `127.0.0.1` by default, which inside a container is the container itself: `-p 9654:9654`
alone doesn't reach it. That is why the configuration above sets `server.host` to `0.0.0.0`, and why it sets a token:
the port is now open to the network of the host, see the warning in
[The server](../configuration/index.md#the-server). To keep it to the host itself, publish it as
`-p 127.0.0.1:9654:9654`.

The [metrics](../reference/metrics.md) listen on every interface of the container anyway. To scrape them from outside
the container, publish their port too: `-p 127.0.0.1:8000:8000` for a Prometheus on the same host, `-p 8000:8000` for
one elsewhere.

## Docker Compose

The same with Docker Compose, in `docker-compose.yml` next to `barcode_server.yaml`:

```yaml
services:
  barcode-server:
    image: markusressel/barcode-server:v2.5.1
    environment:
      - PUID=0
      - PGID=0
    devices:
      - "/dev/input"
    volumes:
      - "./barcode_server.yaml:/app/barcode_server.yaml:ro"
    ports:
      - "9654:9654"
    restart: unless-stopped
```

## Other commands

Arguments after the image name replace `run`:

```shell
docker run --rm -e PUID=0 -e PGID=0 -v ~/barcode-server/barcode_server.yaml:/app/barcode_server.yaml:ro \
  markusressel/barcode-server:v2.5.1 config
```

shows the configuration the container would use, see [Commands](../reference/cli.md#barcode-server-config).
