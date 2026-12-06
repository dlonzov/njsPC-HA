"""Minimal njsPC v10 /state/all payload for tests."""

from __future__ import annotations

HOST = "192.168.1.50"
PORT = 4200
BASE = f"http://{HOST}:{PORT}"

STATE_ALL = {
    "model": "IntelliCenter",
    "freeze": False,
    "mode": {"val": 0, "name": "auto", "desc": "Auto"},
    "clockMode": {"val": 12, "name": "12 Hour"},
    "temps": {
        "units": {"val": 0, "name": "F", "desc": "Fahrenheit"},
        "air": 75,
        "bodies": [
            {
                "id": 1,
                "name": "Pool",
                "circuit": 1,
                "type": {"val": 0, "name": "pool", "desc": "Pool"},
                "temp": 78,
                "setPoint": 84,
                "heatMode": {"val": 1, "name": "heater", "desc": "Heater"},
                "heatStatus": {"val": 1, "name": "heater", "desc": "Heater"},
                "heaterOptions": {"total": 1, "hasCoolSetpoint": False},
            }
        ],
    },
    "heaters": [{"id": 1, "name": "Gas Heater"}],
    "circuits": [
        {
            "id": 1,
            "name": "Pool",
            "isOn": True,
            "type": {"name": "pool", "isLight": False, "val": 1},
        },
        {
            "id": 3,
            "name": "Dimmer",
            "isOn": True,
            "level": 40,
            "type": {"name": "dimmer", "isLight": False, "val": 8},
        },
    ],
    "circuitGroups": [],
    "features": [],
    "lightGroups": [],
    "schedules": [],
    "chemControllers": [],
    "filters": [],
    "virtualCircuits": [],
    "pumps": [
        {
            "id": 1,
            "name": "Filter Pump",
            "type": {
                "name": "vs",
                "val": 1,
                "maxSpeed": True,
                "maxFlow": True,
            },
            "rpm": 3450,
            "watts": 1406,
            "flow": 70,
            "command": 4,
            "minSpeed": 450,
            "maxSpeed": 3450,
            "status": {"val": 0, "name": "ok", "desc": "Ok"},
        }
    ],
    "chlorinators": [
        {
            "id": 1,
            "name": "Salt Cell",
            "type": {"name": "aquarite", "val": 2, "desc": "Aquarite"},
            "body": {"val": 32, "name": "poolspa"},
            # saltLevel is intentionally absent. The cell still needs entities.
            "currentOutput": 30,
            "targetOutput": 50,
            "status": {"val": 0, "name": "ok", "desc": "Ok"},
            "superChlor": False,
            "superChlorHours": 8,
            "superChlorRemaining": 120,
            "poolSetpoint": 50,
            "spaSetpoint": 10,
        }
    ],
}

HEAT_MODES = [
    {"val": 0, "name": "off", "desc": "Off"},
    {"val": 1, "name": "heater", "desc": "Heater"},
]


def install_mocks(aioclient_mock) -> None:
    """Register the HTTP responses setup will request."""
    aioclient_mock.get(f"{BASE}/state/all", json=STATE_ALL)
    aioclient_mock.get(f"{BASE}/config/body/1/heatModes", json=HEAT_MODES)
    aioclient_mock.get(f"{BASE}/config/circuit/3/lightThemes", json=[])
    aioclient_mock.put(f"{BASE}/state/body/setPoint", json={"ok": True})
    aioclient_mock.put(f"{BASE}/state/circuit/setDimmerLevel", json={"ok": True})
    aioclient_mock.put(f"{BASE}/state/chlorinator/superChlorHours", json={"ok": True})
