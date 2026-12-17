# Keep a scanner from typing elsewhere

A scanner is a keyboard, so without barcode-server, a scan is typed into the terminal or the window that has the
focus. This guide makes sure that its keys reach barcode-server only.

## What barcode-server does itself

When barcode-server starts to read a scanner, it grabs the device: from then on, the kernel hands its keys to
barcode-server alone. That is enough in most cases. The keys still reach other programs:

- while barcode-server isn't running,
- in the second after the scanner was plugged in, before barcode-server found it,
- if another program grabbed the scanner first. barcode-server then can't grab it, logs an error, and tries again
  every second.

If that matters, for example on a computer whose screen shows a shop's checkout, a udev rule hides the scanner from
the rest of the system.

## A udev rule

The rule needs the USB vendor and product IDs of the scanner. barcode-server logs them when it starts to read it:

```text
... - barcode_server.barcode - INFO - Reading: /dev/input/event3: Name: BARCODE SCANNER BARCODE SCANNER, Vendor: ffff, Product: 0035
```

`lsusb` shows them too, as `ID ffff:0035`. Check them there: the rule applies to the device with these IDs, whatever it
is.

!!! warning "The device stops working as a keyboard"
    With this rule, the device with these IDs no longer types anywhere, also not when barcode-server isn't running. If
    you take the IDs of your keyboard by mistake, that keyboard stops working when it is plugged in next, or after a
    reboot. Keep a second way in, SSH or another keyboard, until the rule works.

Create `/etc/udev/rules.d/10-barcode.rules`, with your IDs instead of `ffff` and `0035` (four hexadecimal digits each,
in lower case, with leading zeros):

```text
SUBSYSTEM=="input", ACTION=="add", ATTRS{idVendor}=="ffff", ATTRS{idProduct}=="0035", RUN+="/bin/sh -c 'echo remove > /sys$env{DEVPATH}/uevent'"
SUBSYSTEM=="input", ACTION=="add", ATTRS{idVendor}=="ffff", ATTRS{idProduct}=="0035", DEVPATH=="*:1.0/*", KERNEL=="event*", RUN+="/bin/sh -c 'ln -sf /dev/input/$kernel /dev/input/barcode_scanner'"
```

- The first line tells the rest of the system, the desktop for example, that the scanner was removed as soon as it is
  plugged in. Its input device stays, so barcode-server can still read it.
- The second line creates a link with a fixed name, `/dev/input/barcode_scanner`, to the input device of the
  scanner's first USB interface (`:1.0` in its path). That is the keyboard of most scanners: the `S: Sysfs=` line of
  the scanner in `/proc/bus/input/devices` contains `:1.0/` then. Use the interface it shows instead, if it differs.

Load the rules and plug the scanner in again:

```shell
sudo udevadm control --reload
```

```console
$ ls -l /dev/input/barcode_scanner
lrwxrwxrwx 1 root root 16 Dec 17 10:00 /dev/input/barcode_scanner -> /dev/input/event3
```

Then read the scanner by its link, in the [configuration](../configuration/index.md#which-scanners-it-reads):

```yaml
barcode_server:
  device_paths:
    - "/dev/input/barcode_scanner"
```

!!! warning "The link stays when the scanner is unplugged"
    Nothing removes `/dev/input/barcode_scanner` when the scanner goes. Until the scanner is plugged in again, the
    link points to an input device number that the next device plugged in may get, a keyboard for example; and
    barcode-server, which looks at the path every second, then reads that device and grabs it. Plug the scanner in
    before other devices, or remove the link after you unplug it: `sudo rm /dev/input/barcode_scanner`.

A pattern in `devices` that matches the same scanner does no harm: barcode-server reads a device once, by its link,
also when it finds it by its name too. The events then carry the link as `device.path`.

The rule comes from answers on
[Server Fault](https://serverfault.com/questions/385260/bind-usb-keyboard-exclusively-to-specific-application/976557#976557)
and [Stack Overflow](https://stackoverflow.com/questions/63478999/how-to-make-linux-ignore-a-keyboard-while-keeping-it-available-for-my-program-to/63531743#63531743).

## Undo it

Remove the file, load the rules again, remove the link, and plug the scanner in again:

```shell
sudo rm /etc/udev/rules.d/10-barcode.rules
sudo udevadm control --reload
sudo rm /dev/input/barcode_scanner
```
