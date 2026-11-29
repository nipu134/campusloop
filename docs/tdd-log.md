# TDD Log

Rule followed: red (failing test) -> green (minimum code) -> refactor.
Tests live in `tests/`. Record each red/green commit pair in your Git history.

| Feature | Test file | Mocked dependency |
|---|---|---|
| Fine strategies | test_fine_policies.py | none (pure logic) |
| Event bus, notifier factory | test_patterns.py | email/SMS transports |
| User, equipment, loan, notification, report services | test_services.py | database, notifier factory, transports |
| REST API | test_api.py | transports |
| API contract | test_openapi_contract.py | none |
| UI flow | test_selenium_ui.py | none (real browser) |

Run `pytest` to produce the coverage summary for the report.
