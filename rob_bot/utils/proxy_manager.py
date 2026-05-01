import asyncio
import logging
import random
import re
from pathlib import Path

import aiohttp

from rob_bot.config import DATA_DIR

logger = logging.getLogger(__name__)

PROXY_FILE = DATA_DIR / "proxies.txt"
PROXY_PROTOCOLS = ("http", "https", "socks4", "socks5")
PROXY_PATTERNS = [
    re.compile(r'^(https?|socks[45])://([^:]+):([^@]+)@([^:]+):(\d+)$'),
    re.compile(r'^(https?|socks[45])://([^:]+):(\d+):([^:]+):(.+)$'),
    re.compile(r'^(https?|socks[45])://([^:]+):(\d+)$'),
    re.compile(r'^([^:]+):(\d+):([^:]+):(.+)$'),
    re.compile(r'^([^:]+):(\d+)$'),
]


class ProxyManager:
    def __init__(self) -> None:
        self._proxies: list[str] = []
        self._working: list[str] = []
        self._index = 0
        self._lock = asyncio.Lock()

    def load_proxies(self, file_path: Path | None = None) -> int:
        path = file_path or PROXY_FILE
        if not path.exists():
            return 0
        with open(path) as f:
            lines = [line.strip() for line in f if line.strip()]
        self._proxies = []
        for line in lines:
            normalized = self._normalize_proxy(line)
            if normalized:
                self._proxies.append(normalized)
        self._working = self._proxies.copy()
        self._index = 0
        logger.info("Loaded %d proxies", len(self._proxies))
        return len(self._proxies)

    def set_proxies(self, proxy_list: list[str]) -> int:
        self._proxies = []
        for p in proxy_list:
            normalized = self._normalize_proxy(p.strip())
            if normalized:
                self._proxies.append(normalized)
        self._working = self._proxies.copy()
        self._index = 0
        if PROXY_FILE.parent.exists():
            with open(PROXY_FILE, "w") as f:
                f.write("\n".join(self._proxies))
        return len(self._proxies)

    def _normalize_proxy(self, proxy: str) -> str | None:
        proxy = proxy.strip()
        if not proxy:
            return None
        for protocol in PROXY_PROTOCOLS:
            if proxy.startswith(f"{protocol}://"):
                return proxy
        if re.match(r'^\d+\.\d+\.\d+\.\d+:\d+$', proxy):
            return f"http://{proxy}"
        if re.match(r'^\d+\.\d+\.\d+\.\d+:\d+:.+:.+$', proxy):
            parts = proxy.split(":")
            if len(parts) == 4:
                return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        return None

    async def get_proxy(self) -> str | None:
        async with self._lock:
            if not self._working:
                if not self._proxies:
                    return None
                self._working = self._proxies.copy()
                random.shuffle(self._working)
            self._index = (self._index + 1) % len(self._working)
            return self._working[self._index]

    def get_random_proxy(self) -> str | None:
        if not self._working:
            return None
        return random.choice(self._working)

    def remove_proxy(self, proxy: str) -> None:
        if proxy in self._working:
            self._working.remove(proxy)

    @property
    def count(self) -> int:
        return len(self._proxies)

    @property
    def working_count(self) -> int:
        return len(self._working)

    def get_all(self) -> list[str]:
        return self._proxies.copy()

    async def check_proxy(self, proxy: str, timeout: int = 10) -> bool:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://users.roblox.com/v1/users/1",
                    proxy=proxy,
                    timeout=aiohttp.ClientTimeout(total=timeout),
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def check_all_proxies(
        self, concurrency: int = 20, callback=None
    ) -> tuple[list[str], list[str]]:
        working = []
        dead = []
        sem = asyncio.Semaphore(concurrency)

        async def _check(proxy: str):
            async with sem:
                ok = await self.check_proxy(proxy)
                if ok:
                    working.append(proxy)
                else:
                    dead.append(proxy)
                if callback:
                    await callback(proxy, ok, len(working) + len(dead), len(self._proxies))

        await asyncio.gather(*[_check(p) for p in self._proxies])
        self._working = working
        return working, dead


proxy_manager = ProxyManager()
