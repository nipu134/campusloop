# CampusLoop

Campus lab equipment lending system: register users, manage equipment stock,
borrow and return items, calculate role-based late fines, send notifications and
view a summary dashboard. Built for CSE 3206 (Software Engineering Sessional), RUET.

Stack: Flask (Python 3.11), SQLite, pytest, Selenium, GitHub Actions, OpenAPI/Swagger. feature/readme-stack-order

## Modules

1. Users (student / teacher / researcher)
2. Equipment inventory
3. Loans (borrow, return, overdue)
4. Fines (role-based Strategy)
5. Notifications (email / sms / in-app)
6. Reports (dashboard summary)

## Run

```
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 (web UI) and http://127.0.0.1:5000/docs (Swagger UI).
Data is stored in `campusloop.db` (SQLite, created on first run).

## Test

```
pytest                       # all tests + coverage summary
pytest -m "not selenium"     # skip browser test
```

The Selenium test needs Google Chrome installed; it skips itself if Chrome is missing.

## Design patterns

| Pattern  | Category   | Where                                    |
| -------- | ---------- | ---------------------------------------- |
| Strategy | Behavioral | `FinePolicy` subclasses in `services.py` |
| Observer | Behavioral | `EventBus` + loan event handlers         |
| Factory  | Creational | `NotifierFactory`                        |
| Facade   | Structural | `LendingFacade`                          |

Details, UML and rejected alternatives: `docs/design-patterns.md`.

## Business rules

| Role       | Max loan days | Fine                         |
| ---------- | ------------- | ---------------------------- |
| student    | 7             | 10 BDT/day late              |
| teacher    | 14            | 5 BDT/day after 3 grace days |
| researcher | 30            | 7 BDT/day, capped at 500 BDT |

A user can hold at most 3 active loans.

## API

Spec-first contract in `openapi.yaml`; a test fails if routes and spec drift apart.

| Method   | Path                                                     |
| -------- | -------------------------------------------------------- |
| GET/POST | /api/users                                               |
| GET      | /api/users/{user_id}, /api/users/{user_id}/notifications |
| GET/POST | /api/equipment                                           |
| GET      | /api/equipment/{equipment_id}                            |
| GET/POST | /api/loans (`?status=active\|overdue\|returned`)         |
| POST     | /api/loans/{loan_id}/return                              |
| GET      | /api/reports/summary                                     |

## Project layout

```
app.py            Flask routes and app factory
services.py       business logic and design patterns
database.py       SQLite access layer
openapi.yaml      API contract (new tool)
templates/        web UI
tests/            pytest suite (unit, API, contract, Selenium)
docs/             requirements, design, workflow documents
report/           final report material
.github/          CI workflow and PR template
```

## Git workflow

See `docs/git-workflow.md` (branch names, commit style, PR rules).

## Extending

Add a fine policy: subclass `FinePolicy` and register it in `_POLICIES`.
Add a notification channel: subclass `Notifier` and add it to `NotifierFactory._registry`.
Add a reaction to an event: `bus.subscribe("loan.created", handler)`.
## Running tests

pytest -q