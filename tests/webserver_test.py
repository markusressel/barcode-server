import asyncio
import uuid
from unittest.mock import MagicMock

import aiohttp
from aiohttp.test_utils import AioHTTPTestCase

from barcode_server import const
from barcode_server.notifier import BarcodeNotifier
from barcode_server.webserver import Webserver
from tests.websocket_notifier_test import create_barcode_event_mock


class FakePushNotifier(BarcodeNotifier):
    """
    Stands in for the HTTP or MQTT notifier, records what it delivers.
    """

    def __init__(self):
        super().__init__()
        self.sent = []

    async def _send_event(self, event):
        self.sent.append(event)


class WebserverTest(AioHTTPTestCase):
    from barcode_server.config import AppConfig
    from container_app_conf.source.yaml_source import YamlSource

    # load config from test folder
    config = AppConfig(
        singleton=True,
        data_sources=[
            YamlSource("barcode_server", "./tests/")
        ]
    )

    webserver = None

    async def get_application(self):
        barcode_reader = MagicMock()
        barcode_reader.devices = {}
        self.webserver = Webserver(self.config, barcode_reader)
        return self.webserver.create_app()

    def _auth(self, client_id: str = None) -> dict:
        headers = {const.X_Auth_Token: self.config.SERVER_API_TOKEN.value or ""}
        if client_id is not None:
            headers[const.Client_Id] = client_id
        return headers

    async def test_devices(self):
        resp = await self.client.get("/devices", headers=self._auth(str(uuid.uuid4())))
        self.assertEqual(200, resp.status)
        self.assertEqual([], await resp.json())

    async def test_unknown_path_is_404(self):
        resp = await self.client.get("/does-not-exist", headers=self._auth(str(uuid.uuid4())))
        self.assertEqual(404, resp.status)

    async def test_unknown_path_without_auth_is_404(self):
        resp = await self.client.get("/does-not-exist")
        self.assertEqual(404, resp.status)

    async def test_wrong_method_is_405(self):
        resp = await self.client.post("/devices", headers=self._auth(str(uuid.uuid4())))
        self.assertEqual(405, resp.status)

    async def test_known_path_without_token_is_401(self):
        resp = await self.client.get("/devices", headers={const.Client_Id: "x"})
        self.assertEqual(401, resp.status)

    async def _assert_duplicate_rejected(self, use_query: bool):
        client_id = str(uuid.uuid4())
        async with self.client.ws_connect(path='/', headers=self._auth(client_id)) as ws:
            if use_query:
                params = {const.Client_Id: client_id,
                          const.X_Auth_Token: self.config.SERVER_API_TOKEN.value or ""}
                resp = await self.client.get("/", params=params)
            else:
                resp = await self.client.get("/", headers=self._auth(client_id))
            self.assertEqual(400, resp.status)
            await ws.close()

    async def test_duplicate_client_id_header_is_400(self):
        await self._assert_duplicate_rejected(use_query=False)

    async def test_duplicate_client_id_query_is_400(self):
        await self._assert_duplicate_rejected(use_query=True)

    async def test_client_id_does_not_collide_with_push_notifiers(self):
        push_notifier = FakePushNotifier()
        self.webserver.push_notifiers["http"] = push_notifier
        await push_notifier.start()
        try:
            async with self.client.ws_connect(path='/', headers=self._auth("http")) as ws:
                await ws.close()
            # wait for the server to handle the disconnect
            await asyncio.sleep(0.1)

            self.assertTrue(push_notifier.is_running())
            event = create_barcode_event_mock("collision")
            await self.webserver.on_barcode(event)
            await asyncio.sleep(0.1)
            self.assertEqual([event], push_notifier.sent)
        finally:
            await push_notifier.stop()

    async def test_silent_websocket_is_closed(self):
        """
        A client that doesn't answer pings anymore (a connection that broke silently)
        is disconnected, so its Client-ID can connect again.
        """
        self.webserver.websocket_heartbeat = 0.2
        client_id = str(uuid.uuid4())
        # autoping=False: the client doesn't answer the server's pings
        async with self.client.ws_connect(path='/', headers=self._auth(client_id), autoping=False) as ws:
            msg = await ws.receive(timeout=2)
            self.assertEqual(aiohttp.WSMsgType.PING, msg.type)
            # don't answer, the server gives up after the heartbeat timeout
            await asyncio.sleep(0.5)
            self.assertNotIn(client_id, self.webserver.clients)

        # the same Client-ID can connect again
        async with self.client.ws_connect(path='/', headers=self._auth(client_id)) as ws:
            await ws.close()
