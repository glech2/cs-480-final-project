# CS-480 Hotel Management App (Flask + PostgreSQL)

This is a full-stack local web app implementing the required manager/client features on top of your provided schema.

## Project Files

- `app.py` - Flask routes and business logic
- `db.py` - PostgreSQL connection helper (`psycopg2`)
- `templates/` - HTML pages (home/auth/dashboards)
- `static/style.css` - simple styling
- `requirements.txt` - Python dependencies
- `sample_data.sql` - example inserts for demo/testing

## 1) Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 2) Create database and run schema

Set up a PostgreSQL database (example name: `hotel_db`) and execute your schema SQL script exactly as provided.

Then optionally load demo data:

```bash
psql -U postgres -d hotel_db -f sample_data.sql
```

## 3) Configure DB environment variables

The app reads:

- `DB_NAME` (default: `hotel_db`)
- `DB_USER` (default: `postgres`)
- `DB_PASSWORD` (default: `postgres`)
- `DB_HOST` (default: `localhost`)
- `DB_PORT` (default: `5432`)
- `FLASK_SECRET` (optional)

Example:

```bash
export DB_NAME=hotel_db
export DB_USER=postgres
export DB_PASSWORD=your_password
export DB_HOST=localhost
export DB_PORT=5432
export FLASK_SECRET=change-me
```

## 4) Run server

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Notes on required constraints

- Booking overlap is checked in app logic and also protected by your exclusion constraint.
- Client registration/update enforces at least one address and one credit card.
- Review submission is allowed only if the client has completed a stay at that hotel.
- Rating is validated as integer in `[0,10]`.
- Client email uniqueness is enforced by DB and surfaced as an error message.
