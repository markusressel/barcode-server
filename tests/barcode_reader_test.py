import asyncio
import os
import re
import tempfile
import threading
from typing import List, Tuple
from unittest.mock import Mock, patch

from evdev import KeyEvent

from barcode_server.barcode import BarcodeReader
from barcode_server.config import AppConfig
from barcode_server.util import input_device_to_dict
from tests import TestBase
from tests import key_event_reader_test


class InterleavedDevices:
    """
    Fake input devices whose read_loop yields their events in a fixed global order,
    one event at a time, like two scanners typing at the same time.
    """

    def __init__(self, schedule: List[Tuple[str, object]]):
        self._schedule = schedule
        self._position = 0
        self._consumed = {}
        self._condition = threading.Condition()
        self.stop = threading.Event()

    def _next_index(self, name: str):
        with self._condition:
            start = self._consumed.get(name, -1) + 1
            for index in range(start, len(self._schedule)):
                if self._schedule[index][0] == name:
                    self._consumed[name] = index
                    return index
            return None

    def _advance(self):
        with self._condition:
            self._position += 1
            self._condition.notify_all()

    def read_loop_of(self, name: str):
        def read_loop():
            # a new read_loop continues where the last one of this device stopped
            while True:
                index = self._next_index(name)
                if index is None:
                    break
                event = self._schedule[index][1]
                with self._condition:
                    self._condition.wait_for(lambda: self._position >= index, timeout=5)
                try:
                    yield event
                finally:
                    # runs when the reader asks for the next event or stops reading
                    self._advance()
            self.stop.wait()

        return read_loop


class BarcodeReaderTest(TestBase):

    async def test_initialization(self):
        config = AppConfig()
        reader = BarcodeReader(config)
        self.assertIsNotNone(reader)

    async def test_two_scanners_at_the_same_time(self):
        # GIVEN
        def key_events(text: str):
            return key_event_reader_test.KeyEventReaderTest().generate_input_event_sequence(text)

        events_a = key_events("1111")
        events_b = key_events("2222")
        # A and B alternate event by event
        schedule = []
        for a, b in zip(events_a, events_b):
            schedule += [("a", a), ("b", b)]
        devices = InterleavedDevices(schedule)

        def fake_device(name: str):
            device = Mock()
            device.name = name
            device.path = f"/dev/input/{name}"
            device.read_loop = devices.read_loop_of(name)
            return device

        reader = BarcodeReader(AppConfig())
        scanned = []
        done = asyncio.Event()

        async def listener(event):
            scanned.append((event.input_device.name, event.barcode))
            if len(scanned) >= 2:
                done.set()

        reader.add_listener(listener)

        # WHEN
        tasks = [asyncio.create_task(reader._start_reader(fake_device(name))) for name in ["a", "b"]]
        try:
            await asyncio.wait_for(done.wait(), timeout=5)
        finally:
            for task in tasks:
                task.cancel()
            devices.stop.set()

        # THEN
        self.assertEqual([("a", "1111"), ("b", "2222")], sorted(scanned))

    async def test_scanner_found_by_name_and_by_link_is_read_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            # GIVEN: /dev/input/event3 and a udev link to it
            event_path = os.path.join(tmp, "event3")
            link_path = os.path.join(tmp, "barcode_scanner")
            open(event_path, "w").close()
            os.symlink(event_path, link_path)

            def input_device(path):
                device = Mock()
                device.path = path
                device.name = "BARCODE SCANNER BARCODE SCANNER"
                return device

            # WHEN
            with patch("evdev.list_devices", return_value=[event_path]), \
                    patch("evdev.InputDevice", side_effect=input_device):
                result = BarcodeReader._find_devices([re.compile(".*Barcode.*", re.IGNORECASE)], [link_path])

            # THEN: one scanner, by the path from device_paths
            self.assertEqual([link_path], list(result.keys()))

    async def test_scanner_listed_twice_in_device_paths_is_read_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            # GIVEN
            event_path = os.path.join(tmp, "event3")
            link_path = os.path.join(tmp, "barcode_scanner")
            open(event_path, "w").close()
            os.symlink(event_path, link_path)

            def input_device(path):
                device = Mock()
                device.path = path
                device.name = "USB Keyboard"
                return device

            # WHEN
            with patch("evdev.list_devices", return_value=[event_path]), \
                    patch("evdev.InputDevice", side_effect=input_device):
                result = BarcodeReader._find_devices([], [link_path, event_path])

            # THEN: the first entry wins
            self.assertEqual([link_path], list(result.keys()))

    async def test_vendor_and_product_id_have_four_hex_digits(self):
        # GIVEN
        device = Mock()
        device.name = "BARCODE SCANNER BARCODE SCANNER"
        device.path = "/dev/input/event3"
        device.info.vendor = 0xffff
        device.info.product = 0x35

        # WHEN
        result = input_device_to_dict(device)

        # THEN
        self.assertEqual("ffff", result["vendorId"])
        self.assertEqual("0035", result["productId"])
