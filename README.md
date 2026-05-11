# Consent Safety Passport MCP Server

A lightweight MCP-style HTTP server for the Prompt Opinion hackathon project:

**Consent Safety Board: FHIR-Aware Consent Safety Passport**

It exposes one tool:

- `generate_consent_safety_passport`

The tool converts synthetic/de-identified consent review context and linked-agent findings into a structured Consent Safety Passport.

## What it does

The tool returns:

- numeric consent adequacy score
- wrong-site / laterality sentinel
- consent gap severity matrix
- recommended revised consent wording
- pre-op action checklist
- compliance handoff note
- safety boundary

It is deterministic and read-only. It does not query FHIR, search for patients, or update records.

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

Open:

```text
http://localhost:8000/health
http://localhost:8000/mcp
```

## Test initialize

```bash
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"1","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.1"}}}' | jq
```

## Test tools/list

```bash
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"2","method":"tools/list","params":{}}' | jq
```

## Test tools/call

```bash
curl -s http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d @test-call.json | jq
```

## Deploy

Render / Railway / Fly.io / Cloud Run are all acceptable.

The exposed MCP endpoint should be:

```text
https://YOUR_HOST/mcp
```

Add this URL to Prompt Opinion as an MCP server, then attach it to the Consent Review Board Orchestrator in the Tools tab.
