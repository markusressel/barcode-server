# Push scans with HTTP requests

This guide makes barcode-server send every scan to a web server, for example the API of a shop or an inventory
system. The web server doesn't have to know barcode-server: it receives a request for each scan.

## Configure the URL

Add the URL to the [configuration](../configuration/index.md#http-requests):

```yaml
barcode_server:
  devices:
    - ".*Barcode.*"
  http:
    url: "https://shop.example.com/api/barcode"
    headers:
      - "Content-Type: application/json"
      - "Authorization: Bearer 0123456789abcdef"
```

Restart barcode-server. From now on, every scan is a `POST` request to the URL (the option `http.method` changes it to
`GET`, `PUT` or `PATCH`).

## What arrives

The body of the request is the [event](../reference/api.md#events) as JSON:

```http
POST /api/barcode HTTP/1.1
Host: shop.example.com
Content-Type: application/json
Content-Length: 245
Authorization: Bearer 0123456789abcdef

{"id":"0b0e5bd4-3f6c-4bb5-a0de-5c6f2e9e6d51","serverId":"kitchen","date":"2026-12-17T10:00:12.734101","device":{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":" ffff","productId":" 035"},"barcode":"4250168519463"}
```

The headers are those of `http.headers`, plus the ones every request has. barcode-server doesn't set the
`Content-Type` itself: without the header in the configuration, the request says `application/octet-stream`, and
some web frameworks then don't parse the body as JSON.

The event is always in the body, also with `GET`, never in the URL. Many web servers ignore the body of a `GET`
request, so prefer `POST`.

## When the web server fails

barcode-server counts an answer with a status below 400 as delivered. A status of 400 or above, a connection error
or a timeout is a failure (30 seconds to connect, five minutes for the whole request): it waits [`retry_interval`](../configuration/index.md#delivery), two
seconds by default, and sends the same event again. The log shows each failure with its error. Once the event is older
than `drop_event_queue_after`, two hours by default, barcode-server drops it without a message in the log; the events
behind it are probably just as old by then, and go the same way.

Meanwhile, the newer scans wait in the queue, and go out in their order once the web server answers again. So:

- A web server that rejects one event, with `400 Bad Request` for example, holds up all the events behind it for two
  hours. Answer with a 2xx status for every event you received, also one you don't want.
- A retried event has the same `id`: the web server can recognize one it already processed.

barcode-server follows redirects. A `POST` that is redirected with `301`, `302` or `303` arrives at the new address
as a `GET` without the event, and still counts as delivered: give `http.url` the final address, with `https://` and
the right trailing slash.

## Try it

A small receiver that prints each request, to see what barcode-server sends. Save it as `receiver.py` and start it
with `python3 receiver.py`:

```python
from http.server import BaseHTTPRequestHandler, HTTPServer


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        print(self.command, self.headers["Content-Type"], body.decode())
        self.send_response(204)
        self.end_headers()

    do_GET = do_PUT = do_PATCH = do_POST


HTTPServer(("127.0.0.1", 8080), Receiver).serve_forever()
```

Set `http.url` to `http://127.0.0.1:8080/`, restart barcode-server and scan. In Docker, `127.0.0.1` is the container
itself: run the receiver where the container can reach it, and use that address.
