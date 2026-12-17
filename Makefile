PROJECT=barcode_server

docker-image:
	docker build . --file Dockerfile --tag markusressel/barcode-server:latest --no-cache

docker-latest:
	docker build . --file Dockerfile --tag markusressel/barcode-server:latest

build:
	git stash
	python setup.py sdist
	- git stash pop

test:
	poetry run pytest

# The documentation site (zensical.toml), with the pinned Zensical (needs uv): a broken link or anchor fails the build
ZENSICAL = uvx zensical@0.1.7
DOCS_PORT = 8001

docs:
	$(ZENSICAL) build --clean --strict
	python3 scripts/check-terms.py site

# Serve the documentation on http://localhost:8001, rebuilt on changes
docs-serve:
	$(ZENSICAL) serve --dev-addr localhost:$(DOCS_PORT)

.PHONY: docker-image docker-latest build test docs docs-serve
