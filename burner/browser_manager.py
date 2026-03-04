"""Browser runtime helpers.

The identity payload only stores `BrowserProfile`. Actual browser contexts
are created on demand through this module.
"""

from __future__ import annotations

import atexit
from threading import Lock
from typing import Any

from playwright.sync_api import BrowserContext, sync_playwright
from playwright_stealth import Stealth  # type: ignore[import-untyped]

from burner.models import BrowserProfile, BrowserViewport


def default_browser_profile(region: str = "US") -> BrowserProfile:
    region = region.upper()
    locale = "en-US"
    timezone_id = "America/New_York"
    if region == "IN":
        locale = "en-IN"
        timezone_id = "Asia/Kolkata"
    elif region == "UK":
        locale = "en-GB"
        timezone_id = "Europe/London"

    return BrowserProfile(
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36"
        ),
        viewport=BrowserViewport(width=1366, height=768),
        locale=locale,
        timezone_id=timezone_id,
    )


class BrowserManager:
    _instance: "BrowserManager | None" = None
    _init_lock = Lock()

    def __new__(cls) -> "BrowserManager":
        with cls._init_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._start()
            return cls._instance

    def _start(self) -> None:
        self._playwright = sync_playwright().start()
        self._stealth = Stealth()
        self._browser = self._playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
        )
        atexit.register(self.close)

    def new_context(self, profile: BrowserProfile | dict[str, Any]) -> BrowserContext:
        profile_dict = profile if isinstance(profile, dict) else profile.model_dump(mode="python")
        context = self._browser.new_context(**profile_dict)
        self._stealth.apply_stealth_sync(context)
        return context

    def close(self) -> None:
        if getattr(self, "_browser", None):
            self._browser.close()
        if getattr(self, "_playwright", None):
            self._playwright.stop()


def get_browser_manager() -> BrowserManager:
    return BrowserManager()


def open_browser_context(profile: BrowserProfile) -> BrowserContext:
    """Create a browser context from a serialized browser profile."""
    return get_browser_manager().new_context(profile)
