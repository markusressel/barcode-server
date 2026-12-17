import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import aiohttp
import aiomqtt
from aiohttp import web
from aiohttp.test_utils import TestServer

from barcode_server.notifier import BarcodeNotifier
from barcode_server.notifier.http import HttpNotifier
from barcode_server.notifier.mqtt import MQTTNotifier
from barcode_server.util import barcode_event_to_json
from tests import TestBase
from tests.websocket_notifier_test import create_barcode_event_mock


class NotifierTest(TestBase):

    def test_http(self):
        method = "POST"
        url = "test.de"
        headers = []

        reader = HttpNotifier(method, url, headers)
        self.assertIsNotNone(reader)

    async def _start_server(self, status: int) -> tuple[TestServer, list]:
        received = []

        async def target(request: web.Request):
            received.append((request.method, request.path, await request.text()))
            return web.Response(status=status)

        async def redirect_target(request: web.Request):
            received.append((request.method, request.path, await request.text()))
            return web.Response(status=200)

        async def redirecting(request: web.Request):
            received.append((request.method, request.path, await request.text()))
            return web.Response(status=status, headers={"Location": "/target"})

        app = web.Application()
        app.router.add_route("*", "/target", redirect_target)
        app.router.add_route("*", "/endpoint", redirecting if 300 <= status < 400 else target)
        server = TestServer(app, host="127.0.0.1")
        await server.start_server()
        self.addAsyncCleanup(server.close)
        return server, received

    async def test_http_2xx_is_delivered(self):
        server, received = await self._start_server(204)
        notifier = HttpNotifier("POST", str(server.make_url("/endpoint")), ["X-Test: 1"])

        await notifier._send_event(create_barcode_event_mock("123"))

        self.assertEqual(1, len(received))
        self.assertEqual("POST", received[0][0])

    async def test_http_redirect_is_not_followed(self):
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                server, received = await self._start_server(status)
                notifier = HttpNotifier("POST", str(server.make_url("/endpoint")), [])

                with self.assertRaises(aiohttp.ClientResponseError) as cm:
                    await notifier._send_event(create_barcode_event_mock("123"))

                self.assertEqual(status, cm.exception.status)
                # only the original request, the redirect target was never called
                self.assertEqual([("POST", "/endpoint")], [r[:2] for r in received])

    async def test_http_error_status_fails(self):
        server, received = await self._start_server(500)
        notifier = HttpNotifier("POST", str(server.make_url("/endpoint")), [])

        with self.assertRaises(aiohttp.ClientResponseError) as cm:
            await notifier._send_event(create_barcode_event_mock("123"))
        self.assertEqual(500, cm.exception.status)


    async def test_mqtt_publishes_event(self):
        notifier = MQTTNotifier(host="broker.local", port=1884, topic="test/barcode",
                                client_id="test-client", user="user", password="secret",
                                qos=1, retain=True)
        event = create_barcode_event_mock("abcdefg")

        client = AsyncMock()
        created_with = {}

        def create_client(**kwargs):
            # build a real client to check that the installed aiomqtt accepts the arguments
            aiomqtt.Client(**kwargs)
            created_with.update(kwargs)
            return client

        with patch("barcode_server.notifier.mqtt.Client", side_effect=create_client):
            await notifier._send_event(event)

        self.assertEqual("broker.local", created_with["hostname"])
        self.assertEqual("test-client", created_with["identifier"])
        expected_json = barcode_event_to_json(self.config.INSTANCE_ID.value, event)
        client.__aenter__.return_value.publish.assert_awaited_once_with("test/barcode", expected_json, 1, True)


class QueueTest(TestBase):
    """
    The queue of a notifier, with a fake receiver.
    """

    class FakeNotifier(BarcodeNotifier):

        def __init__(self):
            super().__init__()
            self.sent = []
            # set: _send_event blocks until it is cleared
            self.block = asyncio.Event()
            self.sending = asyncio.Event()

        async def _send_event(self, event):
            self.sending.set()
            while self.block.is_set():
                await asyncio.sleep(0.01)
            self.sent.append(event)

    async def _wait_for(self, condition, timeout: float = 2):
        async with asyncio.timeout(timeout):
            while not condition():
                await asyncio.sleep(0.01)

    async def test_event_in_delivery_survives_stop(self):
        notifier = self.FakeNotifier()
        first = create_barcode_event_mock("first")
        second = create_barcode_event_mock("second")
        notifier.block.set()
        await notifier.add_event(first)
        await notifier.add_event(second)
        await notifier.start()

        # stop while the first event is being sent, e.g. a websocket client disconnects
        await notifier.sending.wait()
        await notifier.stop()

        notifier.block.clear()
        await notifier.start()
        await self._wait_for(lambda: len(notifier.sent) == 2)
        await notifier.stop()
        self.assertEqual([first, second], notifier.sent)

    async def test_event_in_retry_survives_stop(self):
        notifier = self.FakeNotifier()
        notifier.retry_interval = timedelta(seconds=60)
        attempts = []

        async def failing_send(event):
            attempts.append(event)
            raise ConnectionError("receiver unreachable")

        original_send = notifier._send_event
        notifier._send_event = failing_send
        event = create_barcode_event_mock("retried")
        await notifier.add_event(event)
        await notifier.start()

        # stop while waiting for the retry
        await self._wait_for(lambda: len(attempts) == 1)
        await notifier.stop()

        notifier._send_event = original_send
        await notifier.start()
        await self._wait_for(lambda: len(notifier.sent) == 1)
        await notifier.stop()
        self.assertEqual([event], notifier.sent)

    async def test_drop_queue_drops_event_in_delivery(self):
        notifier = self.FakeNotifier()
        notifier.block.set()
        await notifier.add_event(create_barcode_event_mock("old"))
        await notifier.start()
        await notifier.sending.wait()
        await notifier.stop()

        await notifier.drop_queue()
        notifier.block.clear()
        new = create_barcode_event_mock("new")
        await notifier.add_event(new)
        await notifier.start()
        await self._wait_for(lambda: len(notifier.sent) == 1)
        await asyncio.sleep(0.05)
        await notifier.stop()
        self.assertEqual([new], notifier.sent)

    async def test_old_events_are_dropped_while_not_running(self):
        notifier = self.FakeNotifier()
        notifier.drop_event_queue_after = timedelta(minutes=1)

        old = create_barcode_event_mock("old")
        old.date = datetime.now() - timedelta(minutes=2)
        await notifier.add_event(old)
        new = create_barcode_event_mock("new")
        await notifier.add_event(new)

        # the queue holds only the events that can still be delivered
        self.assertEqual(1, len(notifier.event_queue))

        await notifier.start()
        await self._wait_for(lambda: len(notifier.sent) == 1)
        await notifier.stop()
        self.assertEqual([new], notifier.sent)
