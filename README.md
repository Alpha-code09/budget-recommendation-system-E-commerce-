# Budget Recommendation Platform (Django + DRF)

## Project Overview
This project provides a modular budget-aware product recommendation backend built with Django and Django REST Framework (DRF).

Core capabilities:
- User profile management (`preferences`, `history`) for personalization.
- Product catalog with searching/filtering.
- Budget request creation with total/per-item constraints.
- Recommendation scoring and knapsack-style optimization under budget limits.
- Modular scraping adapters (Amazon/Flipkart) with dummy fallback data for testing.

## High-Level Architecture
Apps and responsibilities:
- `users`
  - `UserProfile` model with flexible JSON fields for preferences and history.
  - API endpoint: profile get/update.
- `products`
  - `Product` model for normalized catalog records.
  - Product listing API with filters/sorting.
  - `scrapers/` package with pluggable site adapters.
- `budgets`
  - `BudgetRequest` model for budget constraints and gift mode.
  - API endpoints for budget creation and recommendation retrieval.
- `recommendations`
  - `Recommendation` model for ranked outputs per budget request.
  - `services.py` for scoring + knapsack optimization logic.

Flow summary:
1. User stores profile preferences.
2. Products are scraped/seeded into `Product`.
3. User creates a `BudgetRequest`.
4. Recommendation endpoint scores products and runs optimization.
5. Best items are saved as `Recommendation` rows and returned via API.

## API Endpoints
Assuming project root URL includes `path("api/", include("api_urls"))`:
- `GET/PATCH/PUT /api/profile/`
- `GET /api/products/`
- `POST /api/budget-requests/`
- `POST /api/budget-requests/<id>/recommendations/generate/` (compute + persist)
- `GET /api/budget-requests/<id>/recommendations/` (read stored recommendations)

## Setup Instructions

### 1) Create and activate virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2) Create Django project scaffold (if not already present)
This repository already includes:
- `manage.py`
- `config/settings.py`
- `config/urls.py`
- `config/wsgi.py` and `config/asgi.py`

### 3) Register apps in settings
Apps and API routing are already wired by default.

### 4) MySQL Configuration
Install MySQL client dependency (already in requirements: `mysqlclient`).

Example `DATABASES` config in `config/settings.py`:
```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "budget_recommender",
        "USER": "root",
        "PASSWORD": "your_mysql_password",
        "HOST": "127.0.0.1",
        "PORT": "3306",
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    }
}
```

Create database in MySQL:
```sql
CREATE DATABASE budget_recommender CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5) Run migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6) Create superuser (optional)
```bash
python manage.py createsuperuser
```

## Scraping and Seeding Data
The scraping layer is modular and lives in `products/scrapers/`.

### Run scraper seed command
```bash
python manage.py seed_products --query "wireless earbuds" --sites amazon flipkart --limit-per-site 10
```

Command options:
- `--query`: search term used on e-commerce sites.
- `--sites`: one or more keys from scraper registry.
- `--limit-per-site`: maximum parsed products per site.
- `--no-dummy-fallback`: disables fallback sample data.

### Seed via Django shell (alternative)
```python
from products.seed import seed_products_from_query
saved = seed_products_from_query(query="laptop", sites=["amazon", "flipkart"], limit_per_site=5)
print(len(saved))
```

## Running Tests
Run all tests:
```bash
python manage.py test
```

Run app-specific tests:
```bash
python manage.py test users products budgets recommendations
```

Test coverage includes:
- Models: core create/string behavior.
- Views/API: profile, product listing filters, budget create/recommendation retrieval.
- Optimization: scoring formula and knapsack budget constraint logic.

## Run the Project
After migrations:
```bash
python manage.py runserver
```

Web pages:
- `http://127.0.0.1:8000/login/`
- `http://127.0.0.1:8000/register/`
- `http://127.0.0.1:8000/profile/`
- `http://127.0.0.1:8000/budget/`
- `http://127.0.0.1:8000/recommendations/`

## How to Extend the Project

### Add a new scraper site
1. Create a class in `products/scrapers/<site>.py` extending `BaseScraper`.
2. Implement `parse(html, limit)` returning `ScrapedProduct` records.
3. Register it in `SCRAPER_REGISTRY` (`products/scrapers/orchestrator.py`).

### Improve recommendation logic
- Adjust feature engineering in `budgets/views.py`:
  - `_build_preference_match_map`
  - `_build_category_priorities`
- Tune optimization approximation step in `optimize_products_knapsack`.

### Add new API endpoints
- Create serializer + view + URL module in relevant app.
- Include URL module via `api_urls.py`.
- Add unit tests in `<app>/tests/`.

## Notes on Comments and Docstrings
Code in this repository uses:
- Module-level docstrings for purpose and context.
- Function/class docstrings for behavior and inputs.
- Focused inline comments only where logic may be non-obvious (e.g., DP transitions, fallback behavior).
