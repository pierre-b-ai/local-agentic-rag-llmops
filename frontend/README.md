# Frontend

Local Next.js interface for the V0 dense RAG baseline. See the [root README](../README.md) for installation, architecture, offline configuration and validation status.

From this directory, set `$env:NEXT_TELEMETRY_DISABLED='1'`, then run `npm run dev -- --hostname 127.0.0.1 --port 3001`. FastAPI must run on 127.0.0.1:8000. Requests under `/api/` are rewritten to that local backend. Styles use system fonts and plain CSS, without a CDN.

Checks: `npm run lint`, `.\node_modules\.bin\tsc.cmd --noEmit --incremental false`, `npm run build`. Production: `npm run start -- --hostname 127.0.0.1 --port 3001`.
