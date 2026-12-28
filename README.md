# nextops-chatbot-service

Answers questions about the NextOps plant, using notes (RAG) and live readings (tools).

| File | Job |
|---|---|
| `main.py` | Web API: `POST /chat`, `GET /health` |
| `brain.py` | Practice mode (simple rules) and Bedrock mode (Nova Lite) |
| `search.py` | Finds the matching notes |
| `tools.py` | Reads live data from query-service |
| `notes.md` | Machine names and limits. One topic per paragraph |

To use real AI, set `MODE` to `bedrock` in `k8s/app.yaml` and push. The pod gets AWS access
from the `nextops-dev-chatbot` role (Pod Identity), created by `nextops-infra`.
