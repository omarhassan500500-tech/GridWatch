# GridWatch - Agile Scrum Plan

## Project Objective

Develop a smart electricity management system that manages
households, electricity meters, consumption readings,
tariffs and bills, with an AI assistant.

## Methodology

The project follows an Agile Scrum approach.
Remaining work is organized into development sprints.

## Sprint Plan

The first two sprints summarize work already performed.
The remaining sprints describe planned development.

### Sprint 1 - System Foundation

- Configure Flask and PostgreSQL
- Design the ERD and relational schema
- Implement database models and migrations
- Implement database integrity constraints
- Develop the dashboard

Status: Completed

### Sprint 2 - Core Management

- Implement household management
- Implement meter management
- Implement electricity readings
- Prevent duplicate readings
- Protect billed readings
- Verify reading editing and deletion

Status: Final verification

### Sprint 3 - Billing and Reporting

- Implement tariff management
- Implement electricity bill generation
- Implement bill management
- Write SQL reports
- Export data to CSV and JSON

Status: Planned

### Sprint 4 - AI and DevOps

- Integrate the GPT API
- Explain electricity bills
- Provide energy-saving recommendations
- Document and evaluate prompts
- Containerize the application using Docker
- Implement CI/CD using GitHub Actions

Status: Planned

### Sprint 5 - Testing and Quality

- Perform unit and integration testing
- Perform system and acceptance testing
- Automate UI testing using Selenium
- Perform load testing using JMeter
- Compare manual and automated testing
- Test API and database security
- Verify meter data integrity
- Implement monitoring and logging
- Prepare the SQA plan
- Complete reports and demonstration

Status: Planned

## Scrum Board

- Backlog: Future tasks
- Todo: Tasks selected for development
- In Progress: Tasks being developed
- In Review: Tasks awaiting review
- Done: Completed and verified tasks

## Sprint Activities

- Sprint planning
- Daily progress updates
- Sprint review
- Sprint retrospective

## Git Branching Strategy

- main: Stable application
- develop: Integration branch
- feature branches: Individual features

Each new feature is developed on a separate branch.
Pull requests are created for review before merging
into develop. Tested releases are merged into main.

## Definition of Done

A task is complete when:

- Its requirements are implemented.
- Relevant tests pass.
- The code has been reviewed.
- Documentation is updated where needed.
- Changes are merged into the target branch.
