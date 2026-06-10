# Lost & Found Portal

A simple Django-based Lost & Found portal for reporting, searching, and claiming lost items.

## Features

- Report lost and found items with photos and descriptions
- User registration, login, and dashboard
- Item detail pages and claim workflow
- Admin interface for managing items
- (Optional) MPESA payment/integration hooks in `core/mpesa.py`

## Tech stack

- Python 3.12
- Django 6.x
- SQLite (default: `db.sqlite3`)

## Quick start

Prerequisites: a Python 3.12 installation and `venv` support.

1. Create and activate a virtual environment

```bash
python -m venv env
source env/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Apply database migrations

```bash
python manage.py migrate
```

4. (Optional) Create a superuser to access the admin

```bash
python manage.py createsuperuser
```

5. Run the development server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser.

## Configuration notes

- The repository includes `core/mpesa.py` for MPESA-related logic. Configure any required MPESA credentials as environment variables before enabling payment features.
- Settings are in `portal/settings.py`. For production, remember to set `DEBUG = False`, configure `ALLOWED_HOSTS`, and use a proper database and static files setup.

## Project structure (key files)

- `manage.py` — Django CLI entry
- `portal/settings.py` — Django settings
- `core/` — main app (models, views, forms, templates)
- `db.sqlite3` — default SQLite database (created after migrations)

## Running tests

```bash
python manage.py test
```

## Contributing

1. Fork the repo
2. Create a branch for your feature/fix
3. Submit a pull request with a clear description

## License

This project does not include a license file. Add one (e.g., MIT) if you intend to open-source the code.

---
Created for the local Lost & Found Portal project.