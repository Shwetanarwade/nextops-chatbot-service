# nextops-chatbot-service

Answers questions about the NextOps plant, using notes (RAG) and live readings (tools).

| File | Job |
|---|---|
| `main.py` | Web API: `POST /chat`, `GET /health` |
| `brain.py` | Practice mode (simple rules) and Bedrock mode (real AI) |
| `search.py` | Finds the matching notes |
| `tools.py` | Reads live data from query-service |
| `notes.md` | Machine names and limits. One topic per paragraph |

Settings are in `k8s/app.yaml`:

- `MODE`: `bedrock` (real AI) or `practice` (simple rules, free).
- `MODEL_ID`: a model on the `bedrock-mantle` endpoint. The pod's role allows only this one, so
  also change `modules/app-access/chatbot-role.tf` in `nextops-infra`.
- `SEARCH`: `words`, or `meaning` to use Titan embeddings (needs the account's Titan limit raised).

The pod gets AWS access from the `nextops-dev-chatbot` role (Pod Identity). No API key is stored.
