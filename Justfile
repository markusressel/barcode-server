# the documentation site (zensical.toml), with the pinned Zensical (needs uv)
ZENSICAL := "uvx zensical@0.1.7"
DOCS_PORT := "8001"

# List the recipes
default:
    @just --list

# Build the Docker image markusressel/barcode-server:latest without the layer cache
docker-image:
    docker build . --file Dockerfile --tag markusressel/barcode-server:latest --no-cache

# Build the Docker image markusressel/barcode-server:latest
docker-latest:
    docker build . --file Dockerfile --tag markusressel/barcode-server:latest

# Build the source distribution
build:
    git stash
    python setup.py sdist
    -git stash pop

# Run the tests
test:
    poetry run pytest

# Build the documentation into site/; a broken link or anchor fails
docs:
    {{ZENSICAL}} build --clean --strict
    python3 scripts/check-terms.py site

# Serve the documentation on http://localhost:8001, rebuilt on changes
docs-serve:
    {{ZENSICAL}} serve --dev-addr localhost:{{DOCS_PORT}}
