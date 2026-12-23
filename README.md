# To-Do MVP

## Overview
An independently deployable Phase One POC for task and project management via
web, native Expo and authenticated MCP. It excludes AI/LLM behavior. The
[pinned POC policy](https://github.com/ppenumatsa1/agent-blueprints/blob/73b2c6f024d215bb0bfcff1167a112947a309b76/factory/maturity/poc.yaml)
and [project manifest](project-compliance.json) describe applicable scope.
The project owner operates this POC. Its 2-3 hour objective does not waive checks.

## Quickstart
Use Python 3.12 and Node 22; each component's lockfile and manifest specify
dependencies and commands. Configure private values outside Git. See the
[operations runbook](docs/operations-runbook.md) for deployment prerequisites.
Unauthenticated `/health` confirms process availability only, not a working
identity or live end-to-end journey.

## Architecture and documentation
- [Business specification and acceptance](docs/business-specification.md)
- [Technical design and canonical identity flow](docs/technical-design.md)
- [Operations](docs/operations-runbook.md)
- [Decisions](docs/decision-history.md)
- [Acceptance results](verification/acceptance-results.md)
- [REST contract](contracts/api.md)

## Verification and delivery
Component checks and scan coverage are reported in the acceptance record;
structural compliance is not evidence of functional or security acceptance.
The coordinator owns cloud deployment and live A1-A10 acceptance. Required
unverified checks remain visible and block the applicable claims.
