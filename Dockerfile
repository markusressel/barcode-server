# Docker image for barcode-server
# dont use alpine for python builds: https://pythonspeed.com/articles/alpine-docker-python/

# The pinned dependencies of poetry.lock as a requirements file. This stage runs on the platform of the build machine
# (BUILDPLATFORM), not under the emulation of the target platform: Poetry's own dependencies (rapidfuzz, zstandard)
# have no wheels for linux/arm/v7 and took half an hour to compile there.
FROM --platform=$BUILDPLATFORM python:3.13-slim AS requirements
ENV PIP_DISABLE_PIP_VERSION_CHECK=on PIP_NO_CACHE_DIR=on
RUN pip install "poetry==2.3.2" "poetry-plugin-export==1.10.2"
WORKDIR /src
# README.md: pyproject.toml names it, and poetry check needs it
COPY README.md poetry.lock pyproject.toml ./
RUN poetry check --lock \
 && poetry export --only main --format requirements.txt --output requirements.txt

FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=on PIP_NO_CACHE_DIR=on
WORKDIR /app

# The dependencies first, so that a change of the code reuses this layer. evdev (and ruamel-yaml-clib on arm/v7)
# have no wheels and are compiled: the compiler is removed again in the same layer.
COPY --from=requirements /src/requirements.txt ./
RUN apt-get update \
 && apt-get -y install --no-install-recommends gcc libc6-dev linux-libc-dev \
 && pip install --require-hashes -r requirements.txt \
 && apt-get -y purge --auto-remove gcc libc6-dev linux-libc-dev \
 && rm -rf /var/lib/apt/lists/*

# barcode-server itself, without dependencies: they are installed above
COPY README.md pyproject.toml ./
COPY barcode_server barcode_server
RUN pip install --no-deps .

COPY docker docker

ENV PUID=1000 PGID=1000

ENTRYPOINT exec "docker/entrypoint.sh" "barcode-server" "$0" "$@"
CMD [ "run" ]
