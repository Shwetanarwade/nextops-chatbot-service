"""Tools: read-only functions that fetch live plant data from query-service."""
import json
import os
import urllib.request
from datetime import datetime, timezone

from search import NOTES

QUERY_URL = os.getenv("QUERY_URL", "http://query-service:8000")

# The database calls every reading "pressure" and "flow_rate". This is what they mean.
READING_NAMES = {
    "COAL-FEEDER-01": ("pressure_bar", "coal_flow_tph"),
    "FURNACE-01": ("pressure_bar", "flow_rate"),
    "BOILER-01": ("pressure_bar", "steam_flow_tph"),
    "CHIMNEY-01": ("pressure_bar", "nox_mg_per_nm3"),
    "STEAM-LINE-01": ("pressure_bar", "steam_flow_tph"),
    "TURBINE-01": ("pressure_bar", "speed_rpm"),
    "GENERATOR-01": ("pressure_bar", "power_mw"),
    "TRANSFORMER-01": ("voltage_kv", "power_mw"),
    "CONDENSER-01": ("pressure_bar", "flow_rate"),
    "FEEDWATER-01": ("pressure_bar", "water_flow_tph"),
    "COOLING-WATER-01": ("pressure_bar", "flow_rate"),
    "TRANSMISSION-01": ("voltage_kv", "power_mw"),
}

# Sent with the readings, so the model never compares a reading without its limits
NOTE_FOR = {note.split()[0]: note for note in NOTES}


def _get(path):
    with urllib.request.urlopen(QUERY_URL + path, timeout=5) as response:
        return json.load(response)


def _describe(device):
    pressure, flow = READING_NAMES.get(device["device_id"], ("pressure", "flow_rate"))
    seen = device.get("last_seen") or device["timestamp"]
    age = datetime.now(timezone.utc) - datetime.fromisoformat(seen).replace(tzinfo=timezone.utc)
    return {
        "machine": device["device_id"],
        "temperature_c": round(device["temperature"], 2),
        pressure: round(device["pressure"], 2),
        flow: round(device["flow_rate"], 1),
        "health": device["status"].lower(),
        "health_score": device["health_score"],
        "seconds_since_reading": max(0, round(age.total_seconds())),
        "limits": NOTE_FOR.get(device["device_id"], "No limits in the notes."),
    }


def get_machine(machine_id):
    if machine_id not in READING_NAMES:
        raise ValueError(f"Unknown machine: {machine_id}")
    device = _get(f"/devices/{machine_id}/latest")
    return {**_describe(device), "other_readings": device.get("component_metrics") or {}}


def list_machines():
    return [_describe(device) for device in _get("/devices")]


def get_alarms():
    return _get("/alarms")


FUNCTIONS = {"get_machine": get_machine, "list_machines": list_machines, "get_alarms": get_alarms}


def _spec(name, description, properties=None):
    schema = {"type": "object", "properties": properties or {}, "required": list(properties or {})}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": schema}}


# What we tell the AI model about the tools
SPECS = [
    _spec(
        "get_machine",
        "Get the live readings and health of one machine.",
        {"machine_id": {"type": "string", "enum": list(READING_NAMES)}},
    ),
    _spec("list_machines", "Get the live readings and health of all 12 machines."),
    _spec("get_alarms", "Get the alarms that are active now. An empty list means no alarms."),
]


def run(name, arguments):
    # The model sometimes adds an empty argument, {"": ""}. Leave it out.
    return FUNCTIONS[name](**{key: value for key, value in arguments.items() if key})
