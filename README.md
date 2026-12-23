# CommerceHub

E-commerce inventory and fulfillment management prototype.

![Portfolio concept cover (design reference, not a runtime screenshot)](docs/concept-cover.png)

> Original portfolio concept adapted into a new functional local MVP.

## Functionality

- Product inventory and unique SKU validation
- Create orders with server-calculated totals and transactional stock reservation
- Validated fulfillment transitions and stock restoration on cancellation
- Low-stock report and paid revenue metrics

## Try the core workflow

Add a product, create an order with a quantity, verify remaining stock and update fulfillment. Cancelling restores stock. Try the Low-stock report.

## Project-specific limitations

No payment processor, shipping provider, multi-warehouse or real e-commerce storefront. Paid status is managed locally.

## Run locally

Requirements: Python 3.12+, Git (optional). No paid API keys, frontend build step, or cloud account required.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** for the interactive application and **http://127.0.0.1:8000/docs** for its OpenAPI explorer. Each repository is standalone. Use another port if running multiple demos.

The initial launch seeds synthetic demonstration records into `data/demo.sqlite3`. Edits persist in SQLite. To reset the demo, stop the server and remove that local database file (all demo changes will be lost). Set `DEMO_DB` to a different local file if desired.

## Test

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Tests use temporary databases and cover health, frontend file serving, OpenAPI, input validation, seed persistence, and the domain workflow. They do not contact external services.

## Docker (optional)

```bash
docker compose up --build
```

The Compose file binds the demo to localhost and persists the database in a named volume. Stop it with `docker compose down`. The provided CI workflow installs dependencies, runs automated tests, builds a container, and checks the health endpoint; the workflow will run when pushed to GitHub.

## Architecture

```
static/index.html + app.js  ->  FastAPI JSON endpoints  ->  SQLite
                            ->  project.py domain logic
```

- `app.py` — entry point
- `engine.py` — shared storage, transactions, schema validation and endpoints
- `project.py` — project-specific schema, seed data and domain workflows
- `static/` — responsive HTML/CSS/JavaScript
- `tests/` — isolated API/workflow tests
- `docs/concept-cover.png` — original portfolio concept, not a screenshot of this implementation
- `.github/workflows/ci.yml` — automated test and container pipeline

### API overview

- `GET /health` — health check
- `GET /api/schema` — supported collections, fields and actions
- `GET /api/state` — current demo records
- `POST /api/records/{collection}` — validated record creation, where permitted
- `PATCH /api/records/{collection}/{id}` — validated update, where permitted
- `DELETE /api/records/{collection}/{id}` — deletion where permitted
- `POST /api/actions/{action}` — project-specific workflow
- `GET /docs` — OpenAPI documentation

Read IDs and allowed action fields from `/api/state` and `/api/schema`. Actions return structured records or a computed report. Invalid requests return appropriate 4xx responses.

## Important scope and attribution

This is a **new, standalone portfolio MVP** inspired by an illustrative concept, not a historical client project, nor a reproduction of a proprietary application. The concept cover is provided for design context only. All data is fictional. The actual implementation uses FastAPI, SQLite and vanilla JavaScript, not any unimplemented technologies shown in the concept cover.

This demo is intended for local evaluation only. The management interface is unauthenticated, and no production identity, access controls, rate limiting, external service integrations, or deployment hardening are promised. Do not expose it to the public internet or enter confidential data without implementing appropriate controls. A public GitHub source repository does not automatically deploy a live app.

No open-source license has been selected; choose one only after verifying the rights to the source and concept artwork.
