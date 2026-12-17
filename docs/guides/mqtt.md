# Publish scans to MQTT

This guide makes barcode-server publish every scan to an MQTT broker, such as Mosquitto, where any number of programs
can subscribe to it: a home automation system, a script, a dashboard.

!!! warning "Broken in the Docker image 2.5.1"
    The Docker images `v2.5.1` and `latest`, which is built from `master`, contain a wrong version of the MQTT
    library: every delivery fails, and the log repeats
    `TypeError: Client.__init__() got an unexpected keyword argument 'hostname'`. barcode-server installed with pip
    isn't affected; the image `v2.4.2` contains the right library.

## Configure the broker

Add the broker to the [configuration](../configuration/index.md#mqtt):

```yaml
barcode_server:
  id: kitchen
  devices:
    - ".*Barcode.*"
  mqtt:
    host: "mqtt.example.com"
    user: "barcode"
    password: "mypassword"
```

Restart barcode-server. From now on, every scan is a message on the topic `barcode-server/barcode` (option
`mqtt.topic`). The connection has no TLS, so the password travels in plain text: keep the broker in a network you
trust.

## What arrives

The message is the [event](../reference/api.md#events) as JSON. Subscribe to the topic to see it, here with
`mosquitto_sub` of Mosquitto:

```console
$ mosquitto_sub -h mqtt.example.com -u barcode -P mypassword -t barcode-server/barcode
{"id":"0b0e5bd4-3f6c-4bb5-a0de-5c6f2e9e6d51","serverId":"kitchen","date":"2026-12-17T10:00:12.734101","device":{"name":"BARCODE SCANNER BARCODE SCANNER","path":"/dev/input/event3","vendorId":" ffff","productId":" 035"},"barcode":"4250168519463"}
```

With several barcode-servers on one topic, `serverId` tells them apart: set a different `id` for each, and a different
`mqtt.client_id`, because a broker allows one connection per client ID.

## How it is published

barcode-server connects to the broker for every event, publishes it and disconnects. Two options change how the broker
treats the message:

- `mqtt.qos`, `2` by default: the MQTT quality of service, `0` (at most once), `1` (at least once) or `2` (exactly
  once).
- `mqtt.retain`, `false` by default: with `true`, the broker keeps the last event of the topic and hands it to every
  program that subscribes later, also long after the scan. Leave it off, unless the topic should say "the last
  barcode scanned".

If the broker can't be reached or rejects the connection, a wrong password for example, barcode-server tries the
same event again after [`retry_interval`](../configuration/index.md#delivery), and the newer events wait behind it, as
for the
[HTTP requests](http.md#when-the-web-server-fails).
