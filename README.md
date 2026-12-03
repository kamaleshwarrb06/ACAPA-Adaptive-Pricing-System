# ACAPA — Adaptive Conflict-Aware Pricing Algorithm

ACAPA is a research prototype for pricing decision support. It combines machine-learning predictions with conflict analysis and a transaction-aware control envelope. The project includes a React dashboard, a FastAPI backend, PostgreSQL persistence, XGBoost model artifacts, a transaction-driven dual-angle engine, and experimental evaluation outputs.

> **Research scope:** The current implementation contains complementary prediction and transaction-control paths. The XGBoost inference service predicts future demand, stockout risk, and delivery delay. The transaction-driven engine separately evaluates observed state changes, control alignment, event freshness, and bounded authority. Do not interpret this repository as a fully fused end-to-end learned controller. The included training data are constructed/synthetic and do not establish performance on live retail operations.

## Main components

- **Frontend:** React 19 and Vite dashboard under `frontend/`.
- **API:** FastAPI routes for products, predictions, ACAPA analysis, feedback history, and stabilization under `backend/`.
- **Prediction models:** XGBoost demand and delivery-delay regressors plus a stockout classifier under `models/`.
- **ACAPA engines:** state/prediction vector construction, conflict geometry, temporal decay, transactional gradients, rolling event streams, constraint targets, control effects, and the dual-angle envelope under `src/`.
- **Database:** PostgreSQL schema, sample records, row-level change logging, and the `acapa_transition` notification channel under `database/`.
- **Training:** corrected chronological XGBoost notebook under `notebooks/`.
- **Evidence:** selected experimental tables and figures under `results/`.

## Architecture overview

```mermaid
flowchart LR
    UI[React dashboard] --> API[FastAPI backend]
    API --> DB[(PostgreSQL)]
    API --> ML[XGBoost prediction service]
    ML --> PRED[Demand, stockout and delay predictions]
    PRED --> STATE[State / prediction comparison]
    STATE --> API
    DB --> LOG[change_log trigger]
    LOG --> NOTIFY[pg_notify: acapa_transition]
    NOTIFY --> ENGINE[Transactional dual-angle engine]
    ENGINE --> DECISION[HOLD / LIMIT / ALLOW]
    DECISION --> API
```

The prediction and transactional-control components are implemented as distinct processing paths. The API exposes their relevant analysis; it does not establish that one fused ML-plus-transaction engine automatically executes price changes. The control path is advisory/read-only in the included service.

## Repository layout

```text
ACAPA/
├── backend/                 # FastAPI app, API routes and services
├── frontend/                # React + Vite interface (source only)
├── src/                     # ACAPA algorithm and optional worker modules
├── models/                  # XGBoost JSON boosters and feature metadata
├── notebooks/               # Corrected XGBoost training/evaluation notebook
├── data/                    # Constructed training data used by the notebook
├── database/                # PostgreSQL schema and demo seed script
├── results/                 # Selected result tables, summaries and figures
├── docs/                    # Architecture and database notes
├── .env.example
├── .gitignore
└── requirements.txt
```

## Requirements

- Python 3.10 or later (Python 3.11 is recommended)
- PostgreSQL 13 or later
- Node.js 20 or later and npm
- Git

## Setup

### 1. Clone and configure the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ACAPA
cp .env.example .env
```

Edit `.env` and enter the credentials for your own local PostgreSQL instance. The example values are placeholders. **Do not commit `.env`.**

### 2. Create the PostgreSQL database

Create an empty database named `ACAPA_DB` (or set a different name in `.env`). Then run:

```bash
psql -U postgres -d ACAPA_DB -f database/schema.sql
psql -U postgres -d ACAPA_DB -f database/seed_demo.sql
```

The schema creates the product, inventory, order, demand, delivery, change-log, and prediction-feedback tables. Row-level triggers append changes to `change_log` and publish JSON notifications containing `change_id` on the `acapa_transition` channel. PostgreSQL delivers these notifications after the transaction commits.

The demo seed creates three demonstration products and their initial inventory, demand, and delivery metrics. Run the seed before starting a notification listener so the initial seed notifications do not get mistaken for live user activity.

### 3. Install and start the backend

From the repository root:

```bash
python -m venv .venv
# Windows PowerShell: .venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

API health check: `http://127.0.0.1:8000/api/health`  
Interactive API docs: `http://127.0.0.1:8000/docs`

### 4. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). The Vite development server proxies `/api` calls to the FastAPI backend on port 8000.

### 5. Run the transaction-driven engine (optional)

After configuring PostgreSQL and applying the schema, start the separate notification listener from the repository root:

```bash
python src/transactional_stabilization_engine.py
```

It listens on `acapa_transition`, fetches each notified `change_log` row, reconstructs the transaction gradient, and evaluates the configured dual-angle control envelope. The engine is a separate worker process from the FastAPI server. Do not run multiple competing listeners unless you intend to process the same event stream more than once.

### 6. Train and evaluate the XGBoost models

Install the requirements, launch Jupyter from the repository root, and open:

```bash
jupyter lab notebooks/acapa_xgboost_training.ipynb
```

The notebook uses `data/acapa_training_data_v4.csv`. It splits by chronological timestamp cohorts, purges one hourly cohort at each boundary for next-hour labels, selects the stockout probability threshold using validation data, and reports final metrics on the held-out test period. It saves evaluation outputs beneath `results/xgboost_evaluation/` when run.

The dataset is a constructed/synthetic dataset. Report model scores as results on this dataset only; they are not evidence of real-world generalization. The stockout class is rare, so interpret precision, recall, F1, ROC-AUC and PR-AUC together rather than relying on accuracy.

## Database notification contract

`database/schema.sql` creates one trigger function for the five monitored operational tables. It records the before/after row state, a structured JSONB field diff, a short summary, and a new `change_id`. The trigger calls `pg_notify('acapa_transition', ...)` with a JSON payload that contains `change_id`, matching the Python listener's expected payload contract. The listener queries `change_log` after PostgreSQL delivers the notification at commit.

The feedback-history API and optional feedback workers use `acapa_feedback_ledger`; that table is included in the schema. The ledger is populated only when the separate prediction/feedback workflow is run and produces feedback records. To run that optional path after the schema and demo records are loaded:

```bash
# From the repository root, with the virtual environment active
python src/prediction_service.py
python src/feedback_worker.py
```

The prediction service writes forecast records to the feedback ledger. The feedback worker checks for matured predictions every 60 seconds and evaluates them against subsequent observations. After evaluated rows exist, the summary script can be run with `python src/accuracy_evaluator.py`. These are separate worker processes; they are not started automatically by the FastAPI application.

## Security and repository hygiene

- Keep `.env`, database dumps with private records, passwords, API tokens, and local configuration out of Git.
- The source bundle originally contained a hard-coded database password in several files. Those defaults have been removed from the selected source files; set credentials in your local `.env` instead.
- Rotate any password that was previously present in the shared project archive or SQL/client configuration.
- Do not upload raw third-party datasets unless their licences and redistribution terms allow it. The repository keeps the constructed training file and selected derived experiment summaries, not the full downloaded M5, Online Retail II, or Olist datasets.
- `models/` includes small joblib metadata files. Load only project artifacts from a source you trust; pickle-based formats can execute code if tampered with.
- Patent/invention disclosure drafts and technical-inspection reports have intentionally not been included in this public-facing source bundle.


## Corrected XGBoost held-out results

The committed models were evaluated on a chronological test partition of 2,589 rows. The source table covers three product IDs and is constructed/synthetic. The stockout test partition contains only 29 positive examples, so precision and recall must be interpreted with that class imbalance in mind.

| Prediction task | Test metric | Result |
|---|---|---:|
| Demand forecasting | MAE | 2.4116 |
| Demand forecasting | RMSE | 2.9122 |
| Demand forecasting | R² | 0.9700 |
| Stockout classification | Threshold (validation-selected) | 0.39 |
| Stockout classification | Precision | 0.2308 |
| Stockout classification | Recall | 0.6207 |
| Stockout classification | F1 | 0.3364 |
| Stockout classification | ROC-AUC | 0.9801 |
| Stockout classification | PR-AUC (average precision) | 0.2952 |
| Delivery-delay prediction | MAE (minutes) | 2.1855 |
| Delivery-delay prediction | RMSE (minutes) | 2.5746 |
| Delivery-delay prediction | R² | 0.8749 |

The train/validation/test partitions contain 7,776 / 2,589 / 2,589 rows, respectively. One unique hourly timestamp cohort is excluded at each split boundary because the prediction labels refer to the next hour. Full prediction-level evidence and threshold-search results are in `results/xgboost_evaluation/`.

## Experimental results

Selected result summaries, tables and plots are stored in `results/`. They describe the specific synthetic experiments, mapped historical-data projections and implementation checks conducted for this prototype. The repository does not claim causal price elasticity, guaranteed safety, production readiness, or generalization beyond the tested settings.

## License

No open-source licence is included. Add a licence only after deciding which reuse permissions you want to grant. Without a licence, normal copyright restrictions apply.
