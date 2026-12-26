# Easy Ratna Store

Custom e-commerce application for Easy Ratna, built as a Django modular monolith with PostgreSQL. The first scaffold includes the public site shell, Django Admin, local Docker setup, and domain app boundaries. Payment, fulfilment, and marketplace integrations will be added behind those boundaries as their workflows are implemented.

## Prerequisites

- Docker Desktop with Docker Compose v2 for the recommended local setup.
- Python 3.11 or newer if running Django directly on the host.
- Git.

## Run locally with Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

In a second terminal, create the local database tables and staff login:

```powershell
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Open `http://localhost:8000/` for the storefront shell and `http://localhost:8000/admin/` for staff administration. The database is stored in the named `postgres_data` Docker volume.

## Run Django directly on the host

Start PostgreSQL with `docker compose up db`, then in PowerShell:

```powershell
$pythonExe = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
& $pythonExe -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://easyratna:local-dev-password@127.0.0.1:5432/easyratna"
python manage.py migrate
python manage.py runserver
```

## Environments and secrets

`config.settings.local` is for development. Staging and production use `config.settings.staging` and `config.settings.production`. Production requires an explicit secret key, explicit allowed hosts, and PostgreSQL. Put runtime secrets in the host's secret store; never commit `.env`, credentials, database dumps, customer exports, or uploaded product images.

`requirements.in` records the direct dependency ranges. `requirements.txt` is a fully resolved pin set for this scaffold, so local and container installs start from the same versions. Review dependency updates before refreshing that file.

## Current app boundaries

- `catalog`: products, categories, SKUs, and variants
- `inventory`: stock ledger, reservations, and adjustments
- `checkout`: cart and checkout flow
- `orders`: order lifecycle, line items, and returns
- `payments`: payment attempts, refunds, and verified gateway events
- `fulfilment`: shipments, tracking, and delivery outcomes
- `marketplace_sync`: Amazon and Flipkart adapters and reconciliation
- `content`: home page, FAQs, and policy pages
- `notifications`: transactional email and consent-based messaging
- `backoffice`: guided staff workflows that span domains
- `storefront`: public page composition

Keep commerce rules in their owning app. Add a background worker and durable queue when the first retryable integration job is implemented; the worker will use this same repository and release.
