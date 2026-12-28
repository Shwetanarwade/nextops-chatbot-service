"""Decides how to answer: with simple rules (practice) or with AI (bedrock)."""
import json
import os
import re

import tools
from search import search

MODE = os.getenv("MODE", "practice")
MODEL_ID = os.getenv("MODEL_ID", "apac.amazon.nova-lite-v1:0")
MAX_ROUNDS = 5  # stops the model from calling tools forever

RULES = """You help operators of a practice power plant. The readings are simulated.
- For limits and what a machine does, use the notes in the question.
- For current readings, health or alarms, always use a tool. Never guess a number.
- If a reading is more than 120 seconds old, say that it is old.
- If the notes and tools do not have the answer, say you don't know.
- Answer in short, simple sentences."""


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
        if name not in ("machine", "health", "health_score", "seconds_since_reading", "other_readings")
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

_client = None


def _bedrock():
    global _client
    if _client is None:
        import boto3
        from botocore.config import Config

        _client = boto3.client(
            "bedrock-runtime",
            region_name=os.getenv("AWS_REGION", "ap-southeast-2"),
            config=Config(connect_timeout=5, read_timeout=30, retries={"total_max_attempts": 2}),
        )
    return _client


def _run_tool(request):
    """Run one tool the model asked for. Errors go back to the model, so it can explain them."""
    try:
        result, status = tools.run(request["name"], request["input"]), "success"
    except Exception as error:
        print("Tool failed:", request["name"], error)
        result, status = "This tool failed. Live data is not available.", "error"
    return {
        "toolResult": {
            "toolUseId": request["toolUseId"],
            "content": [{"text": json.dumps(result)}],
            "status": status,
        }
    }


def answer_with_ai(question, history):
    notes = [note for _, note in search(question)]
    # The model has no memory, so we send the earlier messages again each time
    messages = [{"role": m["role"], "content": [{"text": m["content"]}]} for m in history]
    prompt = "Notes:\n" + "\n\n".join(notes) + f"\n\nQuestion: {question}"
    messages.append({"role": "user", "content": [{"text": prompt}]})
    used = []

    for _ in range(MAX_ROUNDS):
        response = _bedrock().converse(
            modelId=MODEL_ID,
            system=[{"text": RULES}],
            messages=messages,
            toolConfig={"tools": tools.SPECS},
            inferenceConfig={"maxTokens": 600, "temperature": 0},
        )
        message = response["output"]["message"]
        requests = [block["toolUse"] for block in message["content"] if "toolUse" in block]
        if not requests:
            text = "".join(block.get("text", "") for block in message["content"])
            # Nova sometimes writes its thinking down first. Do not show that part.
            text = re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL).strip()
            return text or "Sorry, I could not write an answer. Please ask again.", notes, used

        # The model wants live data: run the tools and send the results back
        messages.append(message)
        messages.append({"role": "user", "content": [_run_tool(r) for r in requests]})
        used += [r["name"] for r in requests]

    return "Sorry, that took too many steps. Please ask a simpler question.", notes, used


def answer(question, history):
    """Returns (answer, notes used, tools used)."""
    if MODE == "bedrock":
        return answer_with_ai(question, history)
    return answer_with_rules(question, history)
