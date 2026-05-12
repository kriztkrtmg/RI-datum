# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in
this repository.

## Project Overview

**project-datum** is the Renegade Insurance data engineering toolbox. It contains:

- **AgencyMetrics** — Salesforce → Salesforce/Supabase ETL service, deployed as an AWS Lambda
- **CommissionStatementDetails** — Commission Statement sync Lambda
- **PL / CL schema generators** — MongoDB document deployment for Personal and Commercial Line
- **Configurations** — MongoDB config seeder (`md_carrierInformation`, `md_ezlynx_templates`, `md_line_of_business`)
- **DataMigration** — Cross-environment MongoDB collection migrator (DEV → QA → UAT)
- **Azure Pipelines** — Six CI/CD pipeline definitions for schema deploy and migration runs

**Stack:** Python 3, pandas, pymongo, simple-salesforce, supabase-py, boto3, python-dotenv.
Infrastructure: AWS Lambda, AWS S3, AWS CodeDeploy, Azure Pipelines, MongoDB.

## Renegade Engineering Vault

Shared engineering knowledge lives at `~/vaults/renegade` (Obsidian + Git). Read it
before architectural changes, incident response, or unfamiliar onboarding.

- Service notes: `~/vaults/renegade/services/`
- ADRs: `~/vaults/renegade/adrs/`
- Runbooks: `~/vaults/renegade/runbooks/`
- Incidents: `~/vaults/renegade/incidents/`

This service's vault note: `~/vaults/renegade/services/project-datum.md` — create if
missing; document the Agency Metrics ETL data flow, collection migration topology, and
any environment-specific quirks.

## Module Conventions

### AgencyMetrics ETL

- ETL is a 4-phase pipeline: **Connector → Extractor → Transformer → Loader**.
- `agency_metrics_runner.py` is the orchestrator; `lambda_handler.py` wraps it as a subprocess so CloudWatch gets real-time log output.
- Do **not** use `capture_output=True` in `subprocess.Popen` — it buffers output and blocks CloudWatch visibility. Always use the streaming thread pattern in `lambda_handler.py`.
- The 14-minute Lambda timeout guard in `lambda_handler.py` must stay in sync with the actual Lambda function timeout configured in AWS.
- Mapper logic lives in `Transformer/mapper_factory.py`; add new destination-org mappers there, not inline in the runner.

### Schema Generators (PL / CL)

- Source CSVs come from the **DataSOT** repo — never commit CSV data here.
- Azure Pipelines checks out both repos at build time; file paths in pipeline YAML must stay aligned with the `datum/` assembly step.

### DataMigration

- Collection-to-environment mapping is configured as a dict inside `environment_migration.py` — update it for new collections before running migrations.
- Migrations are manual-trigger only; always verify DEV state before promoting to QA or UAT.

### Configurations

- Seeder targets: `md_carrierInformation`, `md_ezlynx_templates`, `md_line_of_business`.
- Uses `python-dotenv` for connection strings (`DEV_MONGO`, `QA_MONGO`, `PROD_MONGO`).

## Credential Handling

- All Salesforce credentials (`username`, `password`, `security_token`) are loaded at
  runtime from `*.ini` config files (gitignored via `.gitignore`).
- All MongoDB connection strings are loaded from `.env` (gitignored).
- Supabase `url` and `key` are loaded from `agency_config.ini` (gitignored).
- **Never hardcode credentials, tokens, or connection strings in source files.**

## Code Style

- Type hints on new functions.
- `python-dotenv` / `configparser` for all config — no hardcoded environment values.
- Log to stdout with flush (`flush=True`) in Lambda modules so CloudWatch captures output in real time.
- Remove debug `print` statements before committing; use the `logger` from `util/logger_config.py`.

## Do Not

- Commit `*.ini`, `*.env`, `*.csv`, or `*.xlsx` files — all are gitignored.
- Add synchronous blocking I/O inside the Lambda handler thread (subprocess streaming threads are the approved pattern).
- Bypass the Extractor/Transformer/Loader separation in AgencyMetrics — data flow changes belong in the appropriate class, not in the runner.
- Modify `.github/CODEOWNERS` — owned by `@renegade-org/renegade-system`.

## When to Update the Vault

- **New ETL destination org or Salesforce org added** → update `services/project-datum.md` and write an ADR.
- **New MongoDB collection added to migration config** → update `services/project-datum.md`.
- **Lambda timeout or batch-size change** → update vault note with rationale.
- **Production data incident** → postmortem in `~/vaults/renegade/incidents/`.
