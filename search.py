"""Finds the notes that match a question. This is the R (retrieval) in RAG.

Try it:  python search.py How hot can the boiler get?
"""
import json
import os
import re
import sys
from pathlib import Path

# Each paragraph in notes.md is one note
NOTES = Path(__file__).with_name("notes.md").read_text(encoding="utf-8").strip().split("\n\n")


# ---------- Way 1 (SEARCH=words): match by words (free, no AWS) ----------

COMMON_WORDS = set(
    "a an and are at be can do does for from get how i in is it its limit me much my of on or "
    "should stay tell the there this to too what when where which who why will with 01".split()
)


def words(text):
    """'Is the Boiler hot?' -> {'boiler', 'hot'}"""
    return set(re.findall(r"[a-z0-9]+", text.lower())) - COMMON_WORDS


def search_by_words(question, count=3):
    note_words = [words(note) for note in NOTES]
    results = []
    for note, in_note in zip(NOTES, note_words):
        in_name = words(note.split()[0])  # the first word is the machine ID
        score = 0
        for word in words(question) & in_note:
            # A word found in few notes tells us more than one found in many
            rarity = 1 / sum(word in other for other in note_words)
            score += rarity * (3 if word in in_name else 1)
        if score > 0:
            results.append((score, note))
    results.sort(key=lambda result: result[0], reverse=True)
    return results[:count]


# ---------- Way 2 (SEARCH=meaning): match by meaning, using Titan on Bedrock ----------

_client = None
_note_vectors = None  # made once, then kept in memory


def embed(text):
    """Ask Titan to turn text into 256 numbers that represent its meaning."""
    global _client
    if _client is None:
        import boto3

        _client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "ap-southeast-2"))
    response = _client.invoke_model(
        modelId=os.getenv("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0"),
        body=json.dumps({"inputText": text, "dimensions": 256, "normalize": True}),
    )
    return json.loads(response["body"].read())["embedding"]


def search_by_meaning(question, count=3):
    global _note_vectors
    if _note_vectors is None:
        _note_vectors = [embed(note) for note in NOTES]
    q = embed(question)
    # Multiply the numbers pair by pair and add up: higher = closer in meaning
    results = [(sum(a * b for a, b in zip(q, v)), note) for v, note in zip(_note_vectors, NOTES)]
    results.sort(key=lambda result: result[0], reverse=True)
    return results[:count]


def search(question):
    if os.getenv("SEARCH", "words") == "meaning":
        return search_by_meaning(question)
    return search_by_words(question)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How hot can the boiler get?"
    print("Question:", question)
    for score, note in search(question):
        print(f"\n[{score:.2f}] {note}")
