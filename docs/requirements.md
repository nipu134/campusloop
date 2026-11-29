# Requirements - CampusLoop

## Problem
University labs lend oscilloscopes, microcontroller boards and similar items using
paper registers. Items go missing, nobody knows who has what, and late returns are
not charged consistently. CampusLoop replaces the register.

## Functional requirements
| ID | Requirement |
|---|---|
| FR1 | Register users with a role (student, teacher, researcher) |
| FR2 | Add equipment with a category and quantity; list and filter it |
| FR3 | Borrow equipment for a number of days within the role limit |
| FR4 | Block borrowing when stock is zero or the user has 3 active loans |
| FR5 | Return equipment and restore stock |
| FR6 | Calculate the late fine using the user's role policy |
| FR7 | Notify the user on borrow and return (email notice when a fine applies) |
| FR8 | List active, overdue and returned loans |
| FR9 | Show a dashboard: users, items, active/overdue loans, fines, top equipment |
| FR10 | Persist all data between runs |

## Non-functional requirements
| ID | Requirement |
|---|---|
| NFR1 | Extensible: new role, channel or event needs no change to existing services |
| NFR2 | Reliability: borrow/return are atomic; a failed notification never blocks a loan |
| NFR3 | Testability: external senders and the database can be replaced by mocks |
| NFR4 | Maintainability: automated tests run on every push; coverage at least 85% |
| NFR5 | Usability: every action possible from one web page |
| NFR6 | Documentation: API described in OpenAPI and browsable at /docs |
| NFR7 | Security basics: parameterised SQL only; UI renders data with textContent (no XSS) |

## User stories
- As a lab assistant, I want to add equipment with quantities so stock is always known.
- As a student, I want to borrow an item for up to 7 days so I can finish my lab work.
- As a teacher, I want a 3-day grace period before fines so small delays are not punished.
- As a researcher, I want 30-day loans with a fine cap for long experiments.
- As a lab assistant, I want an overdue list so I can chase late returns.
- As a user, I want a notification when I borrow or return so I have a record.
- As a department head, I want a summary of usage and fines.

## Use cases
UC1 Borrow equipment. Actor: lab assistant. Pre: user and item exist.
Main flow: select user, item, days -> system checks role limit, stock, active-loan count ->
creates loan, reduces stock -> notification sent.
Alternate: limit exceeded / out of stock / 3 loans -> error shown, nothing changes.

UC2 Return equipment. Actor: lab assistant. Pre: loan is active.
Main flow: press Return -> system computes days late, fine by role -> closes loan, restores
stock -> notification sent (email if fine > 0).
Alternate: loan already returned -> error.

## Prototype / mock-up
```
+--------------------------------------------------------------+
| CampusLoop                                      [API docs]   |
+--------------------------------------------------------------+
| Users 3 | Equipment 2 | Active 1 | Overdue 0 | Fines 0 BDT   |
+----------------+----------------+----------------------------+
| Register user  | Add equipment  | Borrow equipment           |
| Name [      ]  | Name [      ]  | User  [ Nipu (student) v ] |
| Email [     ]  | Category [  ]  | Item  [ Scope [2 left] v ] |
| Role [ v ]     | Qty [ 1 ]      | Days  [ 3 ]    [Borrow]    |
| [Add user]     | [Add equipment]|                            |
+----------------+----------------+----------------------------+
| Loans: # | User | Item | Due | Returned | Fine | [Return]     |
| Stock: # | Name | Category | Available | Total               |
+--------------------------------------------------------------+
```
The working version of this page is `templates/index.html`.

## Process model: Incremental (Agile-style iterations)
Chosen: Incremental delivery in four short iterations, each ending with passing tests.
1. Users + equipment + database
2. Loans + stock rules
3. Fines (Strategy) + notifications (Factory, Observer)
4. Reports, UI, OpenAPI, CI

Why: the core need (borrow/return) is clear from the start, but fine rules and
notifications were expected to change; incremental delivery gives a working system
after every iteration and lets tests guard earlier work.
Rejected: Waterfall. Requirements for fines were not final, and a late discovery would
have meant redoing design and code; a one-person project also gains nothing from long
up-front phases.
