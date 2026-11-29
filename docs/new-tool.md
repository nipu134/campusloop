# New tool: OpenAPI / Swagger (spec-first API documentation and contract testing)

Not practised in the sessional. Learned and applied in this project.

## What it does here
- `openapi.yaml` describes every endpoint, request body, response and error.
- `/docs` serves Swagger UI so the API can be explored and called from the browser.
- `tests/test_openapi_contract.py` fails when a Flask route is missing from the spec
  or the spec documents a route that does not exist.

## Why this choice
The project exposes a REST API that the UI, tests and any future client depend on. A
written contract keeps them in sync, and the contract test turns documentation into
something CI enforces.

## Alternative compared and rejected
Flask-RESTX / flasgger (docs generated from code decorators). Rejected because the docs
become coupled to framework-specific code, hide the API design behind decorators, and
cannot be reviewed as one readable file in a pull request. The spec-first approach keeps
design visible and framework-independent.

## Learning log, challenges, resource evaluation
To be written by you in `report/learning-log.md` as you actually learn and use the tool.
