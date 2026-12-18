# AGENTS.md

barcode-server is a Python daemon (`barcode_server/`) that reads USB barcode scanners through evdev and passes each
scan on over a websocket, HTTP requests and MQTT. Dependencies are managed with uv (`uv.lock`). The recipes are in
the `Justfile` (`just test` runs the tests); the `Makefile` only passes its targets on to just.

## Documentation

The [`docs/`](docs/index.md) folder is the documentation site (Zensical, see `zensical.toml`), published to GitHub
Pages by `.github/workflows/docs.yml` with mike: `dev` for master, a version per release (the tag `v2.5.1` is the
version `2.5.1`). Its sections are folders, as in the navigation:

| Folder | Holds |
|---|---|
| `index.md`, `how-it-works.md` | What barcode-server is, one example, and the ideas behind it (scanners as keyboards, finding and grabbing them, events, receivers and their queues) |
| `getting-started/` | Install, first steps |
| `configuration/` | Every option, the files and environment variables (`index.md`) |
| `guides/` | One goal from start to end: a systemd service, Docker, websocket, HTTP requests, MQTT, exclusive access with udev, Prometheus |
| `reference/` | The commands, the server API and the event format, the keys of the scanner input, the metrics |
| `development/` | How to build and test, pointing to this file |

- A new page goes into the folder of its kind and into `nav` of `zensical.toml`.
- When a change affects what users see or do (a new or changed option, default, endpoint, header, event field,
  metric, key, or a fixed limitation), update the matching pages in the same pull request.
- `just docs` builds the site and must pass: a broken link or anchor fails. `just docs-serve` previews it on
  http://localhost:8001. Both need `uv`. Links between pages are relative (`../configuration/index.md#delivery`,
  anchors as the site makes them); links to files outside `docs/` are absolute GitHub URLs.
- The README links to the site without a version (`https://markusressel.github.io/barcode-server/guides/http/`).
  `pages/404.html` forwards such a link to the version the root shows (`latest`, or `dev` before the first release
  with docs), so a page must keep its path.
- `docs/javascripts/terms.js` links the first mention of a term on each page to the section that explains it, like
  Wikipedia. A new concept with a section of its own gets an entry; `just docs` checks the targets
  (`scripts/check-terms.py`). Write the term the same way everywhere, so it is found: "receiver", "queue", options
  as `server.host` in `code`.
- The colors of the site (`docs/stylesheets/extra.css`) are those of a barcode and its scanner: black bars, white
  paper, the red laser line. Don't put margin or padding on `.md-nav__link--active`: the theme draws its box with its
  own padding.
- The logo (`docs/images/logo.svg`, the logo and favicon of the site and the header of the README) is a barcode with
  the laser line moving over it (CSS animation, off with `prefers-reduced-motion`).
- Notes use the site's admonitions (`!!! note`, `!!! warning "Title"`), not GitHub's `> [!NOTE]`. The README is for
  GitHub and keeps `> [!NOTE]`.
- Before a release, read the pages that the changes since the last release touch against the code, and fix any
  drift in a pull request first: the tag publishes the documentation of that version, which stays as it is.

## Writing docs

The user pages (all but `development/`) are for someone who runs Linux services and knows what a websocket, an HTTP
request and MQTT are, but meets barcode-server for the first time. On a page:

- Full sentences with their verbs. A list of several things is a bulleted list.
- Explain a term with things the reader knows, the first time it appears, then an example. Never explain a term with
  two other new terms.
- Show before you tell: a concept gets a short example (a configuration, a command, an event), and the text says
  which part of it is which.
- One word for one thing: a "scanner" (not a reader or device, except for the input device itself), an "event" (one
  scan as JSON), a "receiver" (a websocket client, the HTTP URL or the MQTT broker), its "queue", the "server API",
  the `Client-ID`. Options are written with their path, `server.host`, `http.url`.
- Each detail has one home, by section, and the others link to it:
    - Home, How it works and Getting started: what it is, why, and one example. No intervals or edge cases.
    - Configuration: every option, what it does, its default, an example.
    - Guides: one goal from start to end; options only as far as the goal needs them.
    - Reference: everything else for users: every command, endpoint, header, event field, key and metric.
    - Development: how to work on the code; the rest is in this file.
- Every statement is true for the code: check it there (and in `container_app_conf` for how the configuration is
  read), not in this file or the README. Don't describe what barcode-server might do. Describe what it does, also
  where that is a bug, until the bug is fixed.
- A warning goes above the command it warns about, not below it.

## Releases

`releasekit release publish X.Y.Z` (see `releasekit.toml`) creates the GitHub release, which creates the tag
`vX.Y.Z`; the tag publishes the package to PyPI, the Docker image `markusressel/barcode-server:vX.Y.Z` and the
documentation of the version. The release notes are written once per release from the merged pull requests
(`releasekit release changes`), so write the title and description of a pull request for users, with upgrade notes
for anything users have to change after updating.
