# GridWatch — Agile Scrum Plan

**Smart Meter Billing System · 27 December 2026**

## Product goal

GridWatch helps electricity staff turn half-hour meter readings into accurate bills. Customers can see how much electricity they used, check what they owe and ask the Gemini assistant how to reduce their usage.

## Sprint plan and progress

The first two sprints summarise the early development work. The remaining sprints cover billing, reporting, the AI assistant, deployment and quality checks. The progress below reflects the feature branches through commit `44860d2`.

| Sprint | Goal | Progress | Evidence and remaining work |
| --- | --- | --- | --- |
| 1. System foundation | Set up Flask, PostgreSQL, migrations, database constraints and the dashboard. | Foundation complete | The initial application is in `93f71f3`. The final ERD was added later in `9de97da`. |
| 2. Core management | Register households and meters, record usage and protect billed readings. | Final verification | The interface showed four locked readings after billing. Verify that attempted edits and deletions leave the stored readings unchanged. |
| 3. Billing and reporting | Apply tariffs, issue bills, record payments and export reports. | Implemented and tested locally | Bill 1 matched the manual calculation. The application rejected a duplicate bill. CSV and JSON matched after the export fix in `8b07d52`. |
| 4. AI and DevOps | Explain bills with Gemini, run the application in Docker and automate checks in GitHub Actions. | Integration checks pending | Docker services ran locally. Five AI responses were evaluated. Confirm the latest workflow result and verify the delivery or deployment stage. |
| 5. Testing and quality | Verify the complete billing process, monitor the service and prepare the release. | In progress | Local testing and the SQA plan are documented. Peer review, integration checks, the final report and the demo remain open. |

## Product backlog

The team gives billing accuracy and data protection the highest priority. The acceptance checks below define the expected behaviour for each story.

| ID | Sprint | Priority | User story | Acceptance check |
| --- | --- | --- | --- | --- |
| GW-01 | 1 | High | As an operator, I want a dashboard so I can check the system before entering data. | The dashboard opens and the health check confirms a working database connection. |
| GW-02 | 2 | High | As a clerk, I want to link a meter to a household and tariff so bills reach the right customer. | The meter directory shows the selected customer, plan and serial number. Duplicate serial numbers are rejected. |
| GW-03 | 2 | High | As a meter operator, I want valid readings so usage is counted once. | The system rejects negative usage and duplicate start times for the same meter. Billed readings cannot be edited or deleted. |
| GW-04 | 3 | High | As a billing officer, I want to set tariff rates so each period has a price. | A rate cannot be negative. If an end time is supplied, it must follow the start time. |
| GW-05 | 3 | High | As a billing officer, I want to preview charges so I can catch mistakes before issuing an invoice. | Four readings totalling 10 kWh at £0.25 per kWh produce one £2.50 bill. A second bill for the same meter and period is rejected. |
| GW-06 | 3 | High | As a customer, I want to see my payment status so I know what I owe. | After payment, bill 1 shows Paid and the outstanding balance is £0.00. |
| GW-07 | 3 | High | As an analyst, I want to export reports so I can compare the data with the invoice. | Authorised CSV and JSON exports agree on the bill ID, dates, usage, payment status and amount. |
| GW-08 | 4 | Medium | As a customer, I want a clear explanation of my bill and ways to save energy. | The assistant gives the correct rate, total and exact billing times. A 20% reduction saves £0.50 on the sample bill. |
| GW-09 | 4 | High | As a developer, I want automated checks so I can find problems before merging. | The workflow builds the application and runs the application and security tests. A failed test fails the check. |
| GW-10 | 5 | High | As an operator, I want to detect service problems so I can investigate failures. | Monitoring shows database status, response times and errors. Request logs show the route and status. |
| GW-11 | 5 | High | As a tester, I want repeatable browser and load tests so I can compare releases. | Selenium covers the ten browser cases. The JMeter plan completes 560 requests with no failed responses. |

## Team responsibilities

| Role | Responsibility |
| --- | --- |
| Product Owner | Orders the backlog, agrees on acceptance checks and reviews the working features against the product goal. |
| Scrum Master | Leads planning, tracks blockers and follows up on improvements from each retrospective. |
| Developers | Build the features, maintain the schema and Docker configuration, write tests and update documentation. |
| Test and review responsibilities | A tester compares actual results with the expected values. A teammate reviews each pull request and records feedback before merging. |

## Sprint activities and board

At planning, the team selects stories, agrees on a sprint goal and assigns each task. During daily updates, members report progress and blockers. At the sprint review, the team demonstrates working features against their acceptance checks. The retrospective identifies an improvement for the next sprint.

Tasks move from **Backlog** to **To do**, **In progress**, **In review** and **Done**. A failed check returns the task to **In progress**.

### Open work for the next review

| Priority | Task | Evidence needed |
| --- | --- | --- |
| High | Verify the billing lock with saved readings in a test database. | Before and after values for an attempted edit and deletion. |
| High | Review the Scrum and application branches, then integrate the changes. | Pull request feedback, resolved comments and passing checks on the combined version. |
| High | Verify the release process. | GitHub Actions run and a record of the delivery or deployment step. |
| Medium | Improve the AI explanation for same-day bills. | A retest showing 00:00–02:00 UTC on 1 December 2026 and claims limited to the selected bill. |
| Medium | Finalise the report and demo. | Reviewed documents and a demonstration from household registration to payment and reporting. |

## Git branching and review

The team uses `main` for stable releases, `develop` for integration and `feature/*` for individual changes. The Scrum plan is on `feature/scrum-plan`. The latest application branch, `feature/ai-assistant-fix`, includes earlier feature commits.

Each pull request identifies the stories it covers and the tests run. A teammate reviews the changes and records feedback. For branches that share earlier commits, the team checks the difference against the target branch to avoid reviewing the same changes twice. After review, the team merges into `develop`, tests the combined application and opens a release pull request into `main`.

## Verification record

| Check | Recorded result |
| --- | --- |
| Application and security | 24 application tests and 10 security tests passed together after the AI login change. |
| Browser automation | 10 Selenium tests passed. The export button check counted the controls. A separate manual check verified the downloaded files. |
| Performance | JMeter recorded 35, 175 and 350 successful requests with 1, 5 and 10 virtual users respectively. |
| System acceptance | All 10 manual checks passed after the browser export retest. |
| AI evaluation | Four responses met the main goal. One gave the correct billing date but omitted the hours. |

These results come from separate local runs. The release review includes a fresh check of the integrated version.

## Definition of Done

A story is done when its acceptance checks pass, a teammate has reviewed the change, the team has resolved review comments, relevant documentation is current and the change is merged into its target branch.
