# Find My Backend API

Base URL: `http://127.0.0.1:5057/api`

All endpoints except `/health`, `/csrf-token`, and `/auth/login` require a Flask session. API clients should retain the session cookie. For browser clients, first call `GET /csrf-token`, then send its `csrf_token` as the `X-CSRFToken` header for every POST/PATCH/DELETE request (including login/logout).

## Authentication

- `POST /auth/login` — JSON: `{ "university_email": "student@uni.edu", "password": "..." }`
- `POST /auth/logout`
- `GET /auth/me`

Login returns the public user object and automatically resolves `STUDENT` or `STAFF`. Account registration is intentionally not exposed: the SRS says accounts are pre-registered. Create approved accounts with `flask --app run.py create-user`.

## Student endpoints

- `POST /listings` — create LOST/FOUND listing. Required JSON fields: `type`, `title`, `description`, `category`, `location`, `item_date`.
- `GET /listings?q=<keyword>` — active, non-deleted listings; searches title and description. Empty query returns all active listings.
- `GET /listings/mine` — current student’s active, non-deleted listings. Accepts the same q filter.
- `GET /listings/{id}` — active listing details plus reporter university email.
- `PATCH /listings/{id}/return` — mark own ACTIVE listing as RETURNED.

Categories: `Electronics`, `Documents`, `Clothing`, `Accessories`, `Other` (the Persian form labels are also accepted and normalized). The API accepts canonical `location`/`item_date` and the existing form aliases `place`/`date`; `desc` is accepted as an alias for `description`. Type: `LOST` or `FOUND`. Dates accept Gregorian `YYYY-MM-DD` and Jalali `YYYY/MM/DD` (Persian and Arabic-Indic digits are accepted); storage is Gregorian SQL DATE. This Jalali input support follows the supplied Persian listing form. Listing images are deliberately not implemented: the user stories explicitly exclude images, despite an older feature-file scenario mentioning them.

## Staff endpoints

- `GET /staff/listings?q=<keyword>` — all non-deleted ACTIVE and RETURNED listings.
- `PATCH /staff/listings/{id}/return` — mark any ACTIVE listing as RETURNED.
- `DELETE /staff/listings/{id}` — soft-delete; record remains in SQLite.

## Error format

Errors use `{ "error": { "code": "...", "message": "...", "fields": { ... } } }`.

- `400` validation/bad request
- `401` unauthenticated or invalid login
- `403` wrong role or ownership
- `404` missing/deleted/unavailable listing
- `409` duplicate RETURNED transition/state conflict

The student management checks follow BR12: authentication/role guard, listing exists and is not deleted, ownership, then returned-state conflict. Status transitions use conditional SQL UPDATE statements so only one concurrent request can win.


## Browser frontend

The Persian student and staff interface is served by Flask at `http://127.0.0.1:5057/`.
Open that URL while the backend is running. It uses same-origin requests, Flask
session cookies, and the `/api/csrf-token` endpoint; do not open `index.html`
directly as a `file://` URL or use a separate static-server origin for this setup.
