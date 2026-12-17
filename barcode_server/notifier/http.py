import logging
from typing import List

import aiohttp
from prometheus_async.aio import time

from barcode_server.barcode import BarcodeEvent
from barcode_server.notifier import BarcodeNotifier
from barcode_server.stats import HTTP_NOTIFIER_TIME
from barcode_server.util import barcode_event_to_json

LOGGER = logging.getLogger(__name__)


class HttpNotifier(BarcodeNotifier):

    def __init__(self, method: str, url: str, headers: List[str]):
        super().__init__()
        self.method = method
        self.url = url
        headers = list(map(lambda x: tuple(x.split(':', 1)), headers))
        self.headers = list(map(lambda x: (x[0].strip(), x[1].strip()), headers))

    @time(HTTP_NOTIFIER_TIME)
    async def _send_event(self, event: BarcodeEvent):
        json = barcode_event_to_json(self.config.INSTANCE_ID.value, event)
        async with aiohttp.ClientSession() as session:
            # a redirected POST would arrive as a GET without the event, so redirects are not followed
            async with session.request(self.method, self.url, headers=self.headers, data=json,
                                       allow_redirects=False) as resp:
                if not 200 <= resp.status < 300:
                    location = resp.headers.get("Location")
                    raise aiohttp.ClientResponseError(
                        resp.request_info, resp.history, status=resp.status, headers=resp.headers,
                        message=f"{resp.reason}" + (f" (redirect to {location})" if location else ""),
                    )
            LOGGER.debug(f"Notified {self.url}: {event.barcode}")
