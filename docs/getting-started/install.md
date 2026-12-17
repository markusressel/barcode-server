# Install

barcode-server runs on Linux: it reads scanners through the kernel's input devices (`/dev/input/event*`). It needs
Python 3.13 or newer, or Docker.

## With pip

barcode-server is on [PyPI](https://pypi.org/project/barcode-server/). Install it into a virtual environment of its
own. `python3 --version` has to say 3.13 or newer; some distributions, Debian and Ubuntu for example, need the package
`python3-venv` for this:

```shell
python3 -m venv ~/.local/share/barcode-server/venv
~/.local/share/barcode-server/venv/bin/pip install barcode-server
```

The command is then `~/.local/share/barcode-server/venv/bin/barcode-server`. Check that it works:

```shell
~/.local/share/barcode-server/venv/bin/barcode-server --version
```

The pages of this site write it as `barcode-server`, as if the `bin` folder of the virtual environment were in your
`PATH`. To run it as a service, at boot and as a user of its own, see [Run it as a service](../guides/service.md).

To update it later, run the same `pip install` with `--upgrade`.

## With Docker

The image `markusressel/barcode-server` on [Docker Hub](https://hub.docker.com/r/markusressel/barcode-server) runs
`barcode-server run` by default. It needs the scanners and a configuration file from the host, see
[Run it in Docker](../guides/docker.md).

## Allow it to read the scanners

The input devices belong to root and the group `input` on most distributions:

```console
$ ls -l /dev/input/event3
crw-rw---- 1 root input 13, 67 Dec 17 09:12 /dev/input/event3
```

The user that runs barcode-server needs to read them, so it has to be in that group.

!!! warning "Members of `input` can read every keyboard"
    The group `input` gives access to all input devices, not only the scanners: a program of that user can read what
    is typed on the keyboard, passwords included. Run barcode-server as a user of its own if other people use the
    computer.

Add the user to the group, here the user `alice`:

```shell
sudo usermod -a -G input alice
```

The change applies to the next login of `alice`: a barcode-server that is already running doesn't get it.

Next: [first steps](first-steps.md).
