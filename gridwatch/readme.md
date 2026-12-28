# GridWatch: UK Carbon Intensity Pipeline

GridWatch collects half-hourly carbon intensity data for the UK electricity grid from the
[Carbon Intensity API](https://carbonintensity.org.uk/). It has two scheduled pipelines, both orchestrated by Kestra:

| Flow | Pattern | Destination |
|---|---|---|
| `01_gridwatch_postgres` | ETL: the GridWatch container fetches, cleans and loads | Local PostgreSQL table `carbon_intensity` |
| `02_gridwatch_datalake` | ELT (extract + load): raw API responses, untouched | GCS bucket (data lake) |

Both are idempotent: rerunning a date, or overlapping dates, never creates duplicates.

---

## Stack

Python 3.13 (uv, pandas, SQLAlchemy, Click) · PostgreSQL 18 · Docker Compose · Kestra 1.1 · Terraform · Google Cloud Storage · BigQuery

---

## Quick start

**Requirements:** Docker, Terraform, a GCP service-account key with Storage Admin + BigQuery Admin.

```bash
# 1. Secrets for Kestra (git-ignored; base64-encoded)
echo "SECRET_PG_PASSWORD=$(echo -n 'root' | base64 -w 0)" > .env_encoded
echo "SECRET_GCP_CREDS=$(base64 -w 0 keys/my-creds.json)" >> .env_encoded

# 2. Start the stack: Postgres, pgAdmin (:8050), Kestra (:8080), Kestra's Postgres
docker compose up -d

# 3. Build the ingest image (in the "jobs" profile, so it doesn't run on `up`)
docker compose --profile jobs build

# 4. Create the GCS bucket and BigQuery dataset
cd terraform && terraform init && terraform apply
```

Then in Kestra: add the KV entries below (namespace `zoomcamp`), import the flows from `flows/`,
and run a backfill from each flow's Triggers tab.

| KV key | Used by |
|---|---|
| `PG_HOST` (`pgdatabase`), `PG_PORT`, `PG_USER`, `PG_DB` | flow 01 |
| `GCP_PROJECT_ID`, `GCP_BUCKET_NAME` | flow 02 |

---

## Scheduling 

- **Daily at 09:00 Europe/London.**
- **Window:** each run loads `[trigger.date − 3 days, trigger.date)`. Consecutive windows overlap, so every
  half-hour is fetched on three runs, which catches late or revised `actual` values and API gaps.
- **Logical dates:** a backfill run for a past date loads the window for *that* date, not "now".
- **Concurrency limit 1 (QUEUE):** overlapping windows never load at the same time.
- **Retries:** exponential, 5 attempts, starting at 30 s, capped at 8 min, for transient API failures.
  A longer outage is covered by the next day's overlapping window.

---

## Flow 01: container → Postgres

Kestra runs the `gridwatch_ingest:v001` image (`io.kestra.plugin.docker.Run`) on the Compose network
`gridwatch_default`, passing the window as `--start` / `--end`.

The script:
1. splits the range into windows of ≤ 14 days (the API maximum);
2. fetches each one and removes the duplicate row where windows meet;
3. converts it to a typed DataFrame (UTC timestamps, nullable integers);
4. loads it in **one transaction**: `CREATE TABLE IF NOT EXISTS`, then `DELETE` the range, then insert.

**Configuration:** run parameters are CLI arguments; connection settings come from environment variables.

| Setting | How | Default |
|---|---|---|
| `--start`, `--end` | CLI (end is **exclusive**; omit for one day) | `--start` required |
| `PG_HOST`, `PG_PORT`, `PG_USER`, `PG_DB` | env vars | `localhost`, `5432`, `root`, `gridwatch` |
| `PG_PASS` | env var, from Kestra secret `PG_PASSWORD` | none |

**Table `carbon_intensity`:** one row per half-hour, all times UTC.

| Column | Type |
|---|---|
| `period_start` | `TIMESTAMPTZ`, primary key |
| `period_end` | `TIMESTAMPTZ` |
| `forecast`, `actual` | `INTEGER` (gCO2/kWh); `actual` nullable |
| `intensity_index` | `VARCHAR` (very low … very high) |

---

## Flow 02: raw data → GCS lake

`http.Download` (API response for the window) → `gcs.Upload`, unchanged.

- **Path:** `gs://<bucket>/carbon-intensity/<yyyy-MM-dd>.json`, one file per daily run, named by its logical date.
  A rerun overwrites the same file.
- **Raw:** the full `{"data": [...]}` response is stored as received; unpacking and typing happen later in BigQuery.
- **Backfill:** 12 months loaded (one file per day since 31 Dec 2025).
- **Deduplication** of the overlapping files is a transform step for Module 3: for each `period_start`,
  keep the row from the newest file.

---

## Infrastructure (Terraform)

`terraform/` has its own state and creates, in `europe-west2`:
- GCS bucket `<project-id>-gridwatch-lake` (aborts incomplete uploads after 1 day; `force_destroy` on, for development)
- BigQuery dataset `gridwatch`

`terraform destroy` followed by `terraform apply` recreates both from code.

---

## API quirks

| Finding | Handling |
|---|---|
| Max 14 days per request | Script splits ranges into ≤ 14-day windows |
| Each response includes one extra half-hour before `from` | Dropped as a duplicate (flow 01); deduplicated later (flow 02) |
| `from` ≥ `to` returns HTTP 400 | Validated before any request |
| `actual` can be missing or late (no NULLs in the last 7 days when checked on 27 Dec 2026; a gap seen on 19 Dec) | 3-day overlapping reload window |
| Times are UTC (`Z`) | Everything stored as timezone-aware UTC |

---

## Project structure

```
gridwatch/
├── gridwatch_ingest.py      # split → fetch → DataFrame → load (Click CLI)
├── dockerfile               # python:3.13-slim + uv; ENTRYPOINT uses an absolute path
├── docker-compose.yaml      # pgdatabase, pgadmin, kestra, kestra_postgres, gridwatch_ingest (profile: jobs)
├── flows/                   # Kestra flows 01 and 02
├── terraform/               # GCS bucket + BigQuery dataset
├── notebook.ipynb           # API exploration
├── pyproject.toml / uv.lock
└── README.md
```

---

## Roadmap

- [x] API exploration, typed DataFrame, CLI, idempotent Postgres load
- [x] Docker image; Kestra in the Compose stack
- [x] Scheduled Kestra flow → Postgres (window, concurrency, retries)
- [x] Terraform: GCS bucket + BigQuery dataset
- [x] Raw data to GCS lake + 12-month backfill
- [ ] Module 3: BigQuery external table → deduplicated, partitioned table
- [ ] Module 4: dbt models and tests
- [ ] Stretch: weather data (Open-Meteo), generation mix

---

## Security notes

- `.env_encoded`, `keys/`, `*.tfstate`, `.terraform/` and `*.tfvars` are git-ignored. Never commit them.
- Credentials in `docker-compose.yaml` (`root`/`root`, Kestra's) are for **local development only**.
- The service account has only Storage Admin + BigQuery Admin.