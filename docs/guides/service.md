# Run it as a service

This guide installs barcode-server so that systemd starts it at boot, as a user of its own that may read the input
devices and nothing else of yours.

## Install it

!!! warning "The user `barcode-server` can read every keyboard"
    It is in the group `input`, which gives access to all input devices, the keyboard included. That is why it is a
    user of its own, without a login.

Create the user, in the group `input`, and a virtual environment for barcode-server in `/opt` (Python 3.13 or newer,
see [Install](../getting-started/install.md#with-pip)):

```shell
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin --groups input barcode-server
sudo python3 -m venv /opt/barcode-server/venv
sudo /opt/barcode-server/venv/bin/pip install barcode-server
```

## Configure it

The service starts barcode-server in `/etc/barcode-server`, so it reads `/etc/barcode-server/barcode_server.yaml`
(see [Where it looks](../configuration/index.md#where-it-looks)). Create it:

```shell
sudo mkdir /etc/barcode-server
sudoedit /etc/barcode-server/barcode_server.yaml
```

```yaml
barcode_server:
  id: kitchen
  devices:
    - ".*Barcode.*"
```

The file may hold a token and passwords, so let only root and barcode-server read it:

```shell
sudo chown root:barcode-server /etc/barcode-server/barcode_server.yaml
sudo chmod 640 /etc/barcode-server/barcode_server.yaml
```

## The service

Create `/etc/systemd/system/barcode-server.service`:

```ini
[Unit]
Description=barcode-server: barcode scanners over a websocket, HTTP and MQTT
Wants=network-online.target
After=network-online.target

[Service]
User=barcode-server
Group=barcode-server
WorkingDirectory=/etc/barcode-server
ExecStart=/opt/barcode-server/venv/bin/barcode-server run
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Start it, also at every boot, and look at its log:

```shell
sudo systemctl daemon-reload
sudo systemctl enable --now barcode-server
journalctl -u barcode-server -f
```

The log should show a "Reading" line for every scanner, as in [First steps](../getting-started/first-steps.md#start-it).
After a change of the configuration file, `sudo systemctl restart barcode-server`.

## Update it

```shell
sudo /opt/barcode-server/venv/bin/pip install --upgrade barcode-server
sudo systemctl restart barcode-server
```
