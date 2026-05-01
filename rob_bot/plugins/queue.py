import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class QueueItem:
    user_id: int
    cookies: list[str]
    params: dict[str, bool]
    is_vip: bool = False
    added_at: float = field(default_factory=time.time)
    check_id: str = ""
    game_check: bool = False
    game_name: str = ""


class CheckQueue:
    def __init__(self, max_concurrent: int = 3) -> None:
        self._vip_queue: asyncio.Queue[QueueItem] = asyncio.Queue()
        self._normal_queue: asyncio.Queue[QueueItem] = asyncio.Queue()
        self._processing: dict[int, QueueItem] = {}
        self._max_concurrent = max_concurrent
        self._sem = asyncio.Semaphore(max_concurrent)

    async def add(self, item: QueueItem) -> int:
        if item.is_vip:
            await self._vip_queue.put(item)
            return self._vip_queue.qsize()
        else:
            await self._normal_queue.put(item)
            return self._normal_queue.qsize() + self._vip_queue.qsize()

    async def get_next(self) -> QueueItem | None:
        if not self._vip_queue.empty():
            return await self._vip_queue.get()
        if not self._normal_queue.empty():
            return await self._normal_queue.get()
        return None

    def get_position(self, user_id: int) -> int:
        pos = 0
        for q in (self._vip_queue, self._normal_queue):
            for item in q._queue:
                pos += 1
                if item.user_id == user_id:
                    return pos
        return 0

    @property
    def total_size(self) -> int:
        return self._vip_queue.qsize() + self._normal_queue.qsize()

    @property
    def processing_count(self) -> int:
        return len(self._processing)

    def is_user_in_queue(self, user_id: int) -> bool:
        for q in (self._vip_queue, self._normal_queue):
            for item in q._queue:
                if item.user_id == user_id:
                    return True
        return user_id in self._processing

    def mark_processing(self, item: QueueItem) -> None:
        self._processing[item.user_id] = item

    def mark_done(self, user_id: int) -> None:
        self._processing.pop(user_id, None)

    def clear_user(self, user_id: int) -> None:
        for q in (self._vip_queue, self._normal_queue):
            q._queue = asyncio.deque(
                item for item in q._queue if item.user_id != user_id
            )
        self._processing.pop(user_id, None)

    def clear_all(self) -> None:
        while not self._vip_queue.empty():
            self._vip_queue.get_nowait()
        while not self._normal_queue.empty():
            self._normal_queue.get_nowait()
        self._processing.clear()


check_queue = CheckQueue()
