"""Pytest fixtures for njsPC-HA."""

from __future__ import annotations

import pytest


class FakeSocketIO:
    """Socket.IO stand-in. Tests never open a network connection."""

    def __init__(self, *args, **kwargs) -> None:
        self.connected = False
        self.url = None

    def on(self, event):
        def decorator(func):
            return func

        return decorator

    def event(self, func):
        return func

    async def connect(self, url):
        self.connected = True
        self.url = url

    async def disconnect(self):
        self.connected = False


@pytest.fixture(scope="session", autouse=True)
def _aiohttp_resolver_thread():
    """Start aiohttp's aiodns resolver before any test snapshots threads.

    The first ClientSession creates a pycares shutdown thread. Home
    Assistant's test harness treats a thread that appears during a test as a
    leak. Starting it once, up front, keeps that thread in the baseline.
    """
    from aiohttp.resolver import AsyncResolver

    AsyncResolver()


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/njspc_ha for every test."""
    yield


@pytest.fixture(autouse=True)
def mock_socketio(monkeypatch):
    """Replace the Socket.IO client before the coordinator connects."""
    monkeypatch.setattr(
        "custom_components.njspc_ha.socketio.AsyncClient",
        FakeSocketIO,
    )
