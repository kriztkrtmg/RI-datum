# project-datum

Data engineering toolbox for the Renegade Insurance platform. Contains schema-deployment
scripts, MongoDB collection-migration pipelines, configuration seeders, and the Agency
Metrics ETL service — all wired into Azure Pipelines and AWS Lambda.

---

## Repository Layout

```
project-datum/
├── AgencyMetrics/          # Salesforce → Salesforce/Supabase ETL (AWS Lambda)
│   ├── Connector/          # Salesforce + Supabase auth wrappers (config.ini)
│   ├── Extractor/          # SOQL queries, branch-agency mapper
│   ├── Transformer/        # Pandas transform pipeline, mapper factory
│   ├── Loader/             # DataLoader (SF bulk upsert) + S3Loader
│   ├── lambda_handler.py   # Lambda entry point — streams subprocess output to CloudWatch
│   └── agency_metrics_runner.py  # 4-phase ETL orchestrator
├── CL/                     # Commercial Line schema generator (MongoDB)
│   └── cl_schema_generator.py
├── PL/                     # Personal Line schema generator (MongoDB)
│   └── pl_schema_generator.py
├── CommissionStatementDetails/   # Commission Statement Details sync (AWS Lambda)
│   ├── lambda_handler.py
│   └── csd_for_pipeline_run_v4.py
├── Configurations/         # MongoDB config seeder (md_carrierInformation, etc.)
│   └── deploy_configurations.py
├── DataMigration/          # Cross-environment MongoDB collection migrator
│   └── environment_migration.py
├── mongo_scripts/          # Ad-hoc indexing and backup utilities
├── scripts/                # Shell helpers: deploy, backup, install_dependencies
├── requirements.txt        # Root-level deps (pandas, pymongo, openpyxl, …)
└── azure-pipelines-*.yml   # CI/CD pipeline definitions
```

---

## Pipelines

| Pipeline | Trigger | Purpose |
|---|---|---|
| `project-datum-deploy-pl-auto` | Manual | Deploy PL AUTO questions/choices/coverages to MongoDB |
| `project-datum-deploy-pl-home` | Manual | Deploy PL HOME questions/choices/coverages to MongoDB |
| `project-datum-qa-migration` | Manual | Migrate MongoDB collections DEV → QA |
| `project-datum-uat-migration` | Manual | Migrate MongoDB collections QA → UAT |
| `project-datum-migrate-collection` | Manual | Migrate named collection(s) to QA or UAT |
| `project-datum-migrate-collection-via-query` | Manual | Migrate filtered documents (single collection) to QA or UAT |

All pipelines assemble a `datum.zip` from this repo plus source-of-truth CSVs from
**DataSOT**, upload to S3, and execute via AWS CodeDeploy.

---

## Agency Metrics ETL

Runs as an **AWS Lambda** function. Extracts agency/retention metrics from Salesforce
(source org), transforms via a Pandas pipeline, and loads into a destination Salesforce
org or Supabase.

**Event payload:**

```json
{
  "source_env":      "prod | qa",
  "destination_env": "prod | qa | dev",
  "destination_org": "salesforce | supabase",
  "test_data_flag":  "true | false"
}
```

Environment variables `SRC_ENV_ARG`, `DEST_ENV_ARG`, `DEST_ORG_ARG`, `TEST_DATA_FLAG`
serve as fallbacks when not passed in the event.

**Runtime config:** `AgencyMetrics/Config/agency_config.ini` (gitignored). Required
sections: `SF-PROD`, `SF-QA`, `SF-DEV`, `SUPABASE-PROD`, `SUPABASE-QA`, `SUPABASE-DEV`.

**Dependencies** (`AgencyMetrics/requirements.txt`):
`simple-salesforce`, `pandas`, `supabase`, `boto3`

---

## Commission Statement Details

Runs as an **AWS Lambda** function. Syncs Commission Statement Detail records from
Salesforce into the target environment.

**Event payload:**

```json
{
  "environment":   "prod | qa",
  "reset_folders": "y | n"
}
```

**Runtime config:** `CommissionStatementDetails/` — reads credentials via `config.ini`
(gitignored). See legacy local-run scripts for format reference.

---

## Schema Generators (PL / CL)

Deploy MongoDB documents for questions, choices, and coverages. Run manually or via
Azure Pipelines. Source CSVs come from the **DataSOT** repo (checked out at pipeline
time).

```bash
# Personal / Commercial Line — example flags
python3 pl_schema_generator.py --questions --choices --coverages
python3 cl_schema_generator.py -q -c -co
```

---

## Configuration Seeder

Seeds reference MongoDB collections (`md_carrierInformation`, `md_ezlynx_templates`,
`md_line_of_business`) across dev/qa/prod environments.

```bash
python3 deploy_configurations.py -env qa --carrierInformation --lineOfBusiness
```

Requires `DEV_MONGO`, `QA_MONGO`, `PROD_MONGO` in `.env` (gitignored).

---

## Environment Migration

Copies named MongoDB collections between environments.

```bash
# Migrate specific collections to QA
python3 environment_migration.py -d qa -c md_choices md_questions

# Migrate filtered documents to UAT
python3 environment_migration.py -d uat -c md_choices -q '{"active": true}'
```

Connection strings are loaded from `.env` (gitignored).

---

## Local Setup

```bash
pip install -r requirements.txt          # root deps (PL/CL/DataMigration)
pip install -r AgencyMetrics/requirements.txt
pip install -r CommissionStatementDetails/requirements.txt

# Copy and fill the relevant config.ini / .env for the module you're running
cp AgencyMetrics/Config/agency_config.ini.example AgencyMetrics/Config/agency_config.ini
```

> **Note:** `.ini` and `.env` files are gitignored. Never commit credentials.

---

## Contributing

- Branch from `master`; open a PR against `master`
- CI pipelines are Azure Pipelines — check `azure-pipelines-*.yml`
- No test suite currently — TBD
