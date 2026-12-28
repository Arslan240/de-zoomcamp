# Data Engineering Zoomcamp: My Work

My notes, code and projects for the [DataTalksClub Data Engineering Zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp),
followed self-paced from December 2026.

**Main project:** [GridWatch](gridwatch/README.md), a UK carbon intensity pipeline that grows with each module.

---

## Progress

| Module | Topic | Status | Where |
|---|---|---|---|
| 1 | Docker, PostgreSQL, SQL, Terraform, GCP | ✅ Done | [`docker-workshop/`](docker-workshop/), [`terraform/`](terraform/) |
| 2 | Workflow orchestration with Kestra | ✅ Done | [`2-workflow-orchesterisation/`](2-workflow-orchesterisation/) |
| 3 | Data warehousing with BigQuery | ⏳ Next | |
| 4 | Analytics engineering with dbt | | |
| 5 | Data platforms | | |
| 6 | Batch processing with Spark | | |
| 7 | Streaming with Kafka | | |
| — | Capstone project | | |

---

## Repository structure

```
de-zoomcamp/
├── docker-workshop/              # Module 1: Docker, Postgres, ingestion script, Compose
├── terraform/                    # Module 1: GCS bucket + BigQuery dataset with Terraform
├── 2-workflow-orchesterisation/  # Module 2: Kestra flows (taxi data → Postgres, GCS, BigQuery)
└── gridwatch/                    # Main project, see its own README
```

---

## Module notes

**Module 1:** containerised a Python ingestion script for NYC taxi data (CSV/Parquet → Postgres),
ran Postgres and pgAdmin with Docker Compose, and provisioned GCP resources with Terraform.

**Module 2:** built Kestra flows that load NYC taxi data into Postgres (staging table + `MERGE`, idempotent),
then into GCS and BigQuery (external table → staging → `MERGE` into a partitioned table),
with schedules and backfills driven by `trigger.date`.

---

## Environment

- Windows + WSL2 (Ubuntu), Docker Engine, VS Code (WSL), uv, Terraform
- GCP project with a service account limited to Storage Admin + BigQuery Admin

## Security

Service-account keys, `.env_encoded` secret files, Terraform state and `.tfvars` are git-ignored and never committed.
Passwords in Compose files are for local development only.