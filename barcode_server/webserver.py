import asyncio
import logging
from typing import Dict, Optional, Tuple

import aiohttp
from aiohttp import web
from aiohttp.web_middlewares import middleware
from prometheus_async.aio import time

from barcode_server.barcode import BarcodeReader, BarcodeEvent
from barcode_server.config import AppConfig
from barcode_server.const import *
from barcode_server.notifier import BarcodeNotifier
from barcode_server.notifier.http import HttpNotifier
from barcode_server.notifier.mqtt import MQTTNotifier
from barcode_server.notifier.ws import WebsocketNotifier
from barcode_server.stats import REST_TIME_DEVICES, WEBSOCKET_CLIENT_COUNT
from barcode_server.util import input_device_to_dict

LOGGER = logging.getLogger(__name__)
routes = web.RouteTableDef()


class Webserver:
    # seconds without a message from a websocket client before barcode-server sends a ping;
    # without a pong within half of it, the connection is closed
    WEBSOCKET_HEARTBEAT = 20

    def __init__(self, config: AppConfig, barcode_reader: BarcodeReader):
        self.config = config
        self.host = config.SERVER_HOST.value
        self.port = config.SERVER_PORT.value

        self.clients = {}
        self.websocket_heartbeat = self.WEBSOCKET_HEARTBEAT

        self.barcode_reader = barcode_reader
        self.barcode_reader.add_listener(self.on_barcode)

        # the HTTP and MQTT notifiers, by name
        self.push_notifiers: Dict[str, BarcodeNotifier] = {}
        # the notifiers of the websocket clients, by Client-ID. Separate from the push notifiers,
        # so a Client-ID like "http" can't take over the HTTP notifier.
        self.websocket_notifiers: Dict[str, WebsocketNotifier] = {}
        if config.HTTP_URL.value is not None:
            http_notifier = HttpNotifier(
                config.HTTP_METHOD.value,
                config.HTTP_URL.value,
                config.HTTP_HEADERS.value)
            self.push_notifiers["http"] = http_notifier

        if config.MQTT_HOST.value is not None:
            mqtt_notifier = MQTTNotifier(
                host=config.MQTT_HOST.value,
                port=config.MQTT_PORT.value,
                client_id=config.MQTT_CLIENT_ID.value,
                user=config.MQTT_USER.value,
                password=config.MQTT_PASSWORD.value,
                topic=config.MQTT_TOPIC.value,
                qos=config.MQTT_QOS.value,
                retain=config.MQTT_RETAIN.value,
            )
            self.push_notifiers["mqtt"] = mqtt_notifier

    async def start(self):
        # start detecting and reading barcode scanners
        await self.barcode_reader.start()
        # start notifier queue processors
        for key, notifier in self.push_notifiers.items():
            LOGGER.debug(f"Starting notifier: {key}")
            await notifier.start()
        LOGGER.info(f"Starting webserver on {self.config.SERVER_HOST.value}:{self.config.SERVER_PORT.value} ...")

        app = self.create_app()
        runner = aiohttp.web.AppRunner(app)
        await runner.setup()
        site = aiohttp.web.TCPSite(
            runner,
            host=self.config.SERVER_HOST.value,
            port=self.config.SERVER_PORT.value
        )
        await site.start()

        # wait forever
        return await asyncio.Event().wait()

    def create_app(self) -> web.Application:
        app = web.Application(middlewares=[self.authentication_middleware])
        app.add_routes(routes)
        return app

    @middleware
    async def authentication_middleware(self, request, handler):
        if request.match_info.http_exception is not None:
            # no route matches the path or method: let aiohttp answer 404 or 405
            return await handler(request)

        error = self._validate_api_token(request)
        if error is not None:
            return error

        client_id, error = self._find_client_id(request)
        if error is not None:
            return error

        if self.clients.get(client_id, None) is not None:
            LOGGER.warning(
                f"Rejecting new connection of already connected client {client_id}: {request.host}")
            return web.HTTPBadRequest()

        return await handler(self, request)

    def _validate_api_token(self, request) -> Optional[web.HTTPClientError]:
        if self.config.SERVER_API_TOKEN.value is None:
            return None

        if X_Auth_Token in request.headers.keys():
            proposed_api_token = request.headers[X_Auth_Token]
        elif X_Auth_Token in request.rel_url.query.keys():
            proposed_api_token = request.rel_url.query[X_Auth_Token]
        else:
            proposed_api_token = None

        if proposed_api_token != self.config.SERVER_API_TOKEN.value:
            LOGGER.warning(f"Rejecting unauthorized connection: {request.host}")
            return web.HTTPUnauthorized()

        return None

    def _find_client_id(self, request) -> Tuple[str, Optional[web.HTTPClientError]]:
        if Client_Id in request.headers.keys():
            client_id = request.headers[Client_Id].lower().strip()
        elif Client_Id in request.rel_url.query.keys():
            client_id = request.rel_url.query[Client_Id].lower().strip()
        else:
            LOGGER.warning(f"Rejecting client without {Client_Id} header: {request.host}")
            return "", web.HTTPBadRequest()

        return client_id, None

    @routes.get(f"/{ENDPOINT_DEVICES}")
    @time(REST_TIME_DEVICES)
    async def devices_handle(self, request):
        import orjson
        device_list = list(map(input_device_to_dict, self.barcode_reader.devices.values()))
        json = orjson.dumps(device_list)
        return web.Response(body=json, content_type="application/json")

    @routes.get("/")
    async def websocket_handler(self, request):
        client_id, error = self._find_client_id(request)
        if error is not None:
            return error

        websocket = web.WebSocketResponse(heartbeat=self.websocket_heartbeat)
        await websocket.prepare(request)

        self.clients[client_id] = websocket
        active_client_count = self.count_active_clients()
        known_client_ids_count = len(self.clients.keys())
        # TODO: report both the mount of currently connected clients, as well as known client ids
        WEBSOCKET_CLIENT_COUNT.set(active_client_count)

        if client_id not in self.websocket_notifiers.keys():
            LOGGER.debug(
                f"New client connected: {client_id} (from {request.host})")

            LOGGER.debug(f"Creating new notifier for client id: {client_id}")
            notifier = WebsocketNotifier(websocket)
            self.websocket_notifiers[client_id] = notifier
        else:
            LOGGER.debug(
                f"Previously seen client reconnected: {client_id} (from {request.host})")

        notifier = self.websocket_notifiers[client_id]
        notifier.websocket = websocket

        if Drop_Event_Queue in request.headers.keys() or Drop_Event_Queue in request.rel_url.query.keys():
            LOGGER.debug(f"Dropping event queue for notifier: {client_id}")
            await notifier.drop_queue()

        LOGGER.debug(f"Starting notifier: {client_id}")
        await notifier.start()

        try:
            async for msg in websocket:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    if msg.data.strip() == 'close':
                        await websocket.close()
                    else:
                        await websocket.send_str(msg.data + '/answer')
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    LOGGER.debug('ws connection closed with exception %s' %
                                 websocket.exception())
        except Exception as e:
            LOGGER.exception(e)
        finally:
            # TODO: should we remove this notifier after some time?
            LOGGER.debug(f"Stopping notifier: {client_id}")
            await notifier.stop()

            self.clients[client_id] = None
            self.clients.pop(client_id)
            active_client_count = self.count_active_clients()
            WEBSOCKET_CLIENT_COUNT.set(active_client_count)
            LOGGER.debug(f"Client disconnected: {client_id} (from {request.host})")
        return websocket

    async def on_barcode(self, event: BarcodeEvent):
        for notifier in list(self.push_notifiers.values()) + list(self.websocket_notifiers.values()):
            await notifier.add_event(event)

    def count_active_clients(self):
        """
        Counts the number of clients with an active websocket connection
        :return: number of active clients
        """
        return len(list(filter(lambda x: x[1] is not None, self.clients.items())))
