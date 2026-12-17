import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer
from unittest.mock import AsyncMock, patch

import aiomqtt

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
