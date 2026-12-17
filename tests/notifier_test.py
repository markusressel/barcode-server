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
