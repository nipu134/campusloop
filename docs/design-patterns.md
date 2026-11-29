# Design Patterns

| # | Pattern | Category | File |
|---|---|---|---|
| 1 | Strategy | Behavioral | `services.py` - `FinePolicy` |
| 2 | Observer | Behavioral | `services.py` - `EventBus` |
| 3 | Factory | Creational | `services.py` - `NotifierFactory` |
| 4 | Facade | Structural | `services.py` - `LendingFacade` |

## 1. Strategy - fine calculation
Problem: each role has different limits and fine rules; an if/elif chain inside
`LoanService` would change every time a rule changes.
Solution: one `FinePolicy` class per role, chosen by `get_fine_policy(role)`.
Rejected alternative: if/elif on role inside `return_loan`. It mixes rules with loan
logic, grows with every role, and cannot be unit-tested role by role.

## 2. Observer - loan events
Problem: borrowing and returning must trigger notifications (and later audit logs,
analytics) without `LoanService` knowing about them.
Solution: `EventBus.publish("loan.created", loan)`; handlers subscribed in the facade.
A failing handler is logged and never breaks the loan.
Rejected alternative: call `notifications.notify()` directly inside `LoanService`.
That couples modules, and a notification error would roll back or break a valid loan.

## 3. Factory - notification channels
Problem: the channel (email, sms, in-app) is only known at runtime, and each channel
needs its own sender.
Solution: `NotifierFactory.create(channel)` returns the right `Notifier`; transports
are injected, so tests replace real gateways with mocks.
Rejected alternative: `if channel == "email": ...` inside `NotificationService`.
Adding a channel would edit existing code; the factory only needs a new registry entry.

## 4. Facade - single entry point
Problem: the API needs users, equipment, loans, notifications, reports and the event
wiring; exposing all of them makes routes know too much.
Solution: `LendingFacade` builds the services, connects the bus, and exposes
`borrow()` and `return_item()`.
Rejected alternative: routes calling each service and publishing events themselves.
Event wiring would be duplicated and easy to forget.

## UML class diagram
Renders automatically on GitHub (Mermaid). Export it as an image for the report.

```mermaid
classDiagram
    class LendingFacade {
        +users: UserService
        +equipment: EquipmentService
        +loans: LoanService
        +notifications: NotificationService
        +reports: ReportService
        +bus: EventBus
        +borrow(user_id, equipment_id, days)
        +return_item(loan_id)
    }
    class UserService { +create() +get() +list_all() }
    class EquipmentService { +add() +get() +list_all() }
    class LoanService { +create() +return_loan() +list_all(status) }
    class NotificationService { +notify() +list_for_user() }
    class ReportService { +summary() }
    class Database { +execute() +query() +query_one() +run_transaction() }

    class FinePolicy { <<abstract>> +max_days +calculate(days_late) }
    class StudentFinePolicy
    class TeacherFinePolicy
    class ResearcherFinePolicy
    FinePolicy <|-- StudentFinePolicy
    FinePolicy <|-- TeacherFinePolicy
    FinePolicy <|-- ResearcherFinePolicy

    class EventBus { +subscribe(event, handler) +publish(event, payload) }

    class NotifierFactory { +create(channel) Notifier }
    class Notifier { <<abstract>> +send(recipient, message) }
    class EmailNotifier
    class SMSNotifier
    class InAppNotifier
    Notifier <|-- EmailNotifier
    Notifier <|-- SMSNotifier
    Notifier <|-- InAppNotifier

    LendingFacade --> UserService
    LendingFacade --> EquipmentService
    LendingFacade --> LoanService
    LendingFacade --> NotificationService
    LendingFacade --> ReportService
    LendingFacade --> EventBus : publishes / subscribes
    LoanService ..> FinePolicy : uses (Strategy)
    NotificationService ..> NotifierFactory : uses (Factory)
    NotifierFactory ..> Notifier : creates
    UserService --> Database
    EquipmentService --> Database
    LoanService --> Database
    NotificationService --> Database
    ReportService --> LoanService
```
