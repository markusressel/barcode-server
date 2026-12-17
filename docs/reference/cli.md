# Commands

```text
barcode-server [--version] [-h | --help] COMMAND
```

`--version`
:   Shows the version, for example `barcode-server, version 2.5.1`.

`-h`, `--help`
:   Shows the commands. After a command, `barcode-server run --help`, it shows the help of that command.

## barcode-server run

Starts barcode-server: it reads the [configuration](../configuration/index.md), starts the
[server API](api.md) and the [metrics](metrics.md), and reads the scanners until it is stopped. It logs to the
terminal (standard error).

++ctrl+c++ stops it. An invalid configuration stops it right at the start, with the error. A scanner that is missing
doesn't: barcode-server keeps looking for it.

Events that are still waiting in a queue are lost when barcode-server stops: the queues are kept in memory only.

The [Docker image](../guides/docker.md) runs this command.

## barcode-server config

Shows the configuration barcode-server ends up with, after reading the files and the environment variables, in TOML:

```console
$ barcode-server config
[barcode_server]
device_paths = []
devices = [ ".*Barcode.*",]
drop_event_queue_after = "2:00:00"
id = "cash-register-1"
log_level = "INFO"
retry_interval = "0:00:02"

[barcode_server.http]
headers = []
method = "POST"

[barcode_server.mqtt]
client_id = "barcode-server"
password = "_REDACTED_"
port = 1883
qos = 2
retain = false
topic = "barcode-server/barcode"

[barcode_server.server]
api_token = "_REDACTED_"
host = "_REDACTED_"
port = 9654

[barcode_server.stats]
port = 8000
```

Options without a value, such as `http.url` here, are left out. `server.host`, `server.api_token` and
`mqtt.password` always show as `_REDACTED_`, set or not. Everything else shows as it is, `http.headers` too: remove
an `Authorization` header or a token in `http.url` before you share the output. An invalid configuration ends
the command with the error that `barcode-server run` would show.
