# Find My backend

Flask modular-monolith REST API with SQLite, based on `docs/SRS.md`, `docs/data-model.md`, `docs/design/architecture.md`, the UML class diagram, activity diagram, and user stories.

## Setup

Python 3.10+ recommended.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set a strong random `SECRET_KEY` in `.env`. For production set `COOKIE_SECURE=1` and serve only over HTTPS.

## Initialize and create accounts

```bash
flask --app run.py init-db
flask --app run.py create-user
```

Create pre-registered users individually. Choose `STUDENT` or `STAFF`. There is deliberately no public registration endpoint because the SRS defines only pre-registered university accounts.

## Run

```bash
python run.py
```

Health check: `GET http://127.0.0.1:5057/api/health`.

## Tests

```bash
pytest -q
```

## Frontend integration

See `API.md`. The API uses cookie-based sessions and CSRF tokens. Get a CSRF token from `/api/csrf-token`, then send it in `X-CSRFToken` for state-changing requests. Keep the cookie jar/session between requests.

## Design decisions tied to project documents

- Uses the two entities in the ERD: `User` and `Listing`; `reporter_id` references `users.id`.
- Implements `STUDENT`/`STAFF`, `LOST`/`FOUND`, `ACTIVE`/`RETURNED`, and the five fixed category labels.
- Enforces all SRS length constraints, trimmed text, normalized email, and date-not-in-future validation. Accepts the existing Persian form field aliases (`place`, `date`, `desc`) and category labels, normalizing them to the SRS schema.
- Uses `is_deleted` soft deletion; never physically deletes listings through the API.
- Students see only active, non-deleted listings; staff see all non-deleted listings.
- Listing detail responses expose only reporter university email, never password hashes.
- No messaging, matching, notifications, image uploads, password reset, public registration, or online ownership verification are added because they are outside the approved SRS scope. The older `view_item_details.feature` mentions images, but the user stories explicitly exclude them.
