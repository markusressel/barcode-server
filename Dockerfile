# Docker image for barcode-server
# dont use alpine for python builds: https://pythonspeed.com/articles/alpine-docker-python/

# uv for the build machine's platform (BUILDPLATFORM): the stage below runs there
FROM --platform=$BUILDPLATFORM ghcr.io/astral-sh/uv:0.13.15 AS uv

# The pinned dependencies of uv.lock as a requirements file, and the wheel of barcode-server. This stage runs on the
# platform of the build machine, not under the emulation of the target platform, which is slow; the wheel is pure
# Python, the same for every platform.
FROM --platform=$BUILDPLATFORM python:3.13-slim AS build
COPY --from=uv /uv /bin/uv
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project --format requirements.txt --output-file requirements.txt
# README.md and LICENSE: pyproject.toml names them
COPY README.md LICENSE ./
COPY barcode_server barcode_server
RUN uv build --wheel --out-dir dist

FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=on PIP_NO_CACHE_DIR=on
WORKDIR /app

# The dependencies first, so that a change of the code reuses this layer. evdev (and ruamel-yaml-clib on arm/v7)
# have no wheels and are compiled: the compiler is removed again in the same layer.
COPY --from=build /src/requirements.txt ./
RUN apt-get update \
 && apt-get -y install --no-install-recommends gcc libc6-dev linux-libc-dev \
 && pip install --require-hashes -r requirements.txt \
 && apt-get -y purge --auto-remove gcc libc6-dev linux-libc-dev \
 && rm -rf /var/lib/apt/lists/*

# barcode-server itself, without dependencies: they are installed above
COPY --from=build /src/dist/*.whl /tmp/
RUN pip install --no-deps /tmp/*.whl && rm /tmp/*.whl

COPY docker docker

ENV PUID=1000 PGID=1000

ENTRYPOINT exec "docker/entrypoint.sh" "barcode-server" "$0" "$@"
CMD [ "run" ]
