import asyncio
import logging
from asyncio import Task
from collections import deque
from datetime import datetime
from typing import Deque, Optional

from barcode_server.barcode import BarcodeEvent
from barcode_server.config import AppConfig

LOGGER = logging.getLogger(__name__)


class BarcodeNotifier:
    """
    Base class for a notifier.

    Events wait in a queue and are sent one at a time, in order. An event leaves the queue only after it was sent
    (or dropped because it is too old), so an event whose delivery is interrupted by stop() is sent again first
    after the next start().
    """

    def __init__(self):
        self.config = AppConfig()
        self.drop_event_queue_after = self.config.DROP_EVENT_QUEUE_AFTER.value
        self.retry_interval = self.config.RETRY_INTERVAL.value
        self.event_queue: Deque[BarcodeEvent] = deque()
        self._queue_not_empty = asyncio.Event()
        self.processor_task: Optional[Task] = None

    def is_running(self) -> bool:
        return self.processor_task is not None

    async def start(self):
        """
        Starts the event processor of this notifier
        """
        if self.processor_task is not None:
            return
        self.processor_task = asyncio.create_task(self.event_processor())

    async def stop(self):
        """
        Stops the event processor of this notifier
        """
        if self.processor_task is None:
            return

        task = self.processor_task
        self.processor_task = None
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def drop_queue(self):
        """
        Drops all items in the event queue
        """
        running = self.is_running()
        # stop if currently running
        if running:
            await self.stop()

        self.event_queue.clear()

        # restart if it was running
        if running:
            await self.start()

    def _drop_old_events(self):
        """
        Drops the events at the head of the queue that are older than drop_event_queue_after
        """
        now = datetime.now()
        while len(self.event_queue) > 0 and now - self.event_queue[0].date >= self.drop_event_queue_after:
            self.event_queue.popleft()

    def _remove_delivered(self, event: BarcodeEvent):
        """
        Removes the given event from the head of the queue, unless it is gone already
        (dropped meanwhile because it got too old)
        """
        if len(self.event_queue) > 0 and self.event_queue[0] is event:
            self.event_queue.popleft()

    async def event_processor(self):
        """
        Processes the event queue
        """
        while True:
            try:
                self._drop_old_events()
                if len(self.event_queue) == 0:
                    self._queue_not_empty.clear()
                    await self._queue_not_empty.wait()
                    continue

                # the event stays at the head of the queue until it was sent
                event = self.event_queue[0]
                try:
                    await self._send_event(event)
                    self._remove_delivered(event)
                except Exception as ex:
                    LOGGER.exception(ex)
                    await asyncio.sleep(self.retry_interval.total_seconds())

            except Exception as ex:
                LOGGER.exception(ex)

    async def add_event(self, event: BarcodeEvent):
        """
        Adds an event to the event queue
        """
        # also drop old events here, so the queue of a receiver that doesn't take any events
        # (a websocket client that doesn't come back) doesn't grow forever
        self._drop_old_events()
        self.event_queue.append(event)
        self._queue_not_empty.set()

    async def _send_event(self, event: BarcodeEvent):
        """
        Sends the given event to the notification target
        :param event: barcode event
        """
        raise NotImplementedError()
