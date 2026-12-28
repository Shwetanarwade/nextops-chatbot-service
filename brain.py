"""Decides how to answer: with simple rules (practice) or with AI (bedrock)."""
import json
import os
import re
import urllib.error
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

import tools
from search import search

MODE = os.getenv("MODE", "practice")
MODEL_ID = os.getenv("MODEL_ID", "openai.gpt-oss-120b")
REGION = os.getenv("AWS_REGION", "ap-southeast-2")
MAX_ROUNDS = 5  # stops the model from calling tools forever

RULES = """You help operators of a practice power plant. The readings are simulated.
- For limits and what a machine does, use the notes in the question or the limits from the tools.
- To find machines outside their limits, check every machine from list_machines.
- For current readings, health or alarms, always use a tool. Never guess a number.
- If a reading is more than 120 seconds old, say that it is old.
- If the notes and tools do not have the answer, say you don't know.
- Answer in short, simple sentences. Plain text only, no Markdown."""


# ---------- Practice mode: simple rules, no AI ----------


UNITS = {
    "_c": "°C", "_bar": "bar", "_kv": "kV", "_mw": "MW", "_rpm": "RPM", "_tph": "T/h", "_mg_per_nm3": "mg/Nm³",
}


def _reading(name, value):
    """'temperature_c', 540.8 -> 'temperature 540.8 °C'"""
    for ending, unit in UNITS.items():
        if name.endswith(ending):
            return f"{name.removesuffix(ending).replace('_', ' ')} {value} {unit}"
    return f"{name.replace('_', ' ')} {value}"


def _sentence(machine):
    readings = ", ".join(
        _reading(name, value)
        for name, value in machine.items()
        if name not in ("machine", "health", "health_score", "seconds_since_reading", "limits", "other_readings")
    )
    return (
        f"{machine['machine']}: {readings}. Health: {machine['health']} "
        f"({machine['health_score']}/100), read {machine['seconds_since_reading']} seconds ago."
    )


def answer_with_rules(question, history):
    text = question.lower()
    notes = [note for _, note in search(question)]

    if "alarm" in text and "above" not in text:
        alarms = tools.get_alarms()
        lines = [f"{a.get('assetId') or a.get('device_id')}: {a['message']}" for a in alarms]
        return "\n".join(["Active alarms:"] + lines) if lines else "No active alarms.", [], ["get_alarms"]

    if re.search(r"\b(all|every|machines|plant|summary|overview)\b", text):
        machines = tools.list_machines()
        return "\n".join(_sentence(m) for m in machines) or "No readings yet.", [], ["list_machines"]

    if not notes:
        return "I don't know. Try asking about a machine, for example the boiler.", [], []

    machine_id = notes[0].split()[0]
    if machine_id not in tools.READING_NAMES:  # the note about the health score
        return notes[0], notes[:1], []
    live = _sentence(tools.get_machine(machine_id))
    return f"Live reading\n{live}\n\nFrom the notes\n{notes[0]}", notes[:1], ["get_machine"]


# ---------- Bedrock mode: the AI model reads the notes and uses the tools ----------


class AIError(Exception):
    def __init__(self, status, details):
        super().__init__(f"{status} {details}")
        self.status = status


_session = boto3.Session()


def ask_bedrock(messages, allow_tools=True):
    """Send the conversation to the model on Bedrock and return its message."""
    url = f"https://bedrock-mantle.{REGION}.api.aws/v1/chat/completions"
    body = json.dumps({
        "model": MODEL_ID,
        "messages": messages,
        "tools": tools.SPECS,
        "tool_choice": "auto" if allow_tools else "none",
        "max_tokens": 2000,
        "temperature": 0,
    }).encode()
    # Sign the request with the pod's temporary AWS credentials (no API key needed)
    signed = AWSRequest("POST", url, data=body, headers={"Content-Type": "application/json"})
    SigV4Auth(_session.get_credentials().get_frozen_credentials(), "bedrock-mantle", REGION).add_auth(signed)
    request = urllib.request.Request(url, body, dict(signed.headers))
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)["choices"][0]["message"]
    except urllib.error.HTTPError as error:
        raise AIError(error.code, error.read().decode(errors="replace")[:300]) from error
    except OSError as error:  # no connection, or no reply in time
        raise AIError(0, error) from error


def _run_tool(call):
    """Run one tool the model asked for. Errors go back to the model, so it can explain them."""
    name = call["function"]["name"]
    try:
        result = tools.run(name, json.loads(call["function"]["arguments"] or "{}"))
    except Exception as error:
        print("Tool failed:", name, error)
        result = "This tool failed. Live data is not available."
    return {"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)}


def answer_with_ai(question, history):
    notes = [note for _, note in search(question)]
    prompt = "Notes:\n" + "\n\n".join(notes) + f"\n\nQuestion: {question}"
    # The model has no memory, so we send the earlier messages again each time
    messages = [{"role": "system", "content": RULES}, *history, {"role": "user", "content": prompt}]
    used = []

    for round_number in range(1, MAX_ROUNDS + 1):
        # In the last round it must answer with what it has
        message = ask_bedrock(messages, allow_tools=round_number < MAX_ROUNDS)
        calls = message.get("tool_calls")
        if not calls:
            answer = (message.get("content") or "").strip()
            return answer or "Sorry, I could not write an answer. Please ask again.", notes, used

        # The model wants live data: run the tools and send the results back
        messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
        messages += [_run_tool(call) for call in calls]
        used += [call["function"]["name"] for call in calls]

    return "Sorry, that took too many steps. Please ask a simpler question.", notes, used


def answer(question, history):
    """Returns (answer, notes used, tools used)."""
    if MODE == "bedrock":
        return answer_with_ai(question, history)
    return answer_with_rules(question, history)
