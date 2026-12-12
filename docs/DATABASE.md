# Database

PostgreSQL (SQLite works as a fallback). Django models + migrations are the single source of truth for the schema;
this page explains the design. Last verified with PostgreSQL 16, Django 5.2.

## Who is in the database?

* **People asking for help are NOT users.** They never register and enter no personal data. The only things we
  receive from them are **live data**: what they send (typed text, or the transcript of a voice message) and their
  **location**. Nothing identifies them: no name, phone, e-mail, account or IP address is stored.
* **Staff and admins** are the only people with logins (`accounts.User`): provider staff answer requests for a
  facility; admins verify data and approve staff.

## Entity diagram

```mermaid
erDiagram
  USER ||--o{ PROVIDER_STAFF : "works as"
  FACILITY ||--o{ PROVIDER_STAFF : "employs"
  FACILITY ||--o| FACILITY_STATUS : "reports"
  FACILITY ||--o{ UNIT : "owns"
  EMERGENCY_REQUEST ||--|{ LOCATION_UPDATE : "tracks"
  EMERGENCY_REQUEST ||--o{ DISPATCH : "answered by"
  FACILITY ||--o{ DISPATCH : "handles"
  UNIT |o--o{ DISPATCH : "assigned"
  EMERGENCY_REQUEST ||--o{ STATUS_EVENT : "logs"
```

## Apps and tables

| App | Table (Django model) | Purpose |
|---|---|---|
| `accounts` | `User` | Login for **staff and admins only**. `role` = `provider_staff` or `admin`. Replaces Django's default user. |
| `hospitals` | `Facility` | Every hospital, police station, fire station and ambulance station. Each is also a "service provider". |
| `hospitals` | `FacilityStatus` | What a facility's own staff report: 24h, beds, ICU, NICU, blood bank. |
| `hospitals` | `Unit` | A vehicle a facility can send (ambulance, fire truck, police car). |
| `hospitals` | `ProviderStaff` | Links a staff login to a facility. `is_approved` must be set by an admin. |
| `emergencies` | `EmergencyRequest` | One emergency: message text, input method (text/voice), category (suggested + confirmed), latest location, status, and a secret `public_id`. |
| `emergencies` | `LocationUpdate` | Position reports sent while the request is open, so responders see where the person is *now*. |
| `emergencies` | `Dispatch` | One facility (and optionally one unit) answering a request. A request can have several. |
| `emergencies` | `StatusEvent` | Append-only history of every status change (audit trail, response-time statistics). |

Dependencies run one way only: `accounts` <- `hospitals` <- `emergencies`.

## How a person follows their own request without an account

When a request is created, the backend returns its `public_id` (a random UUID). The person's phone keeps it and uses it to
read the status, send location updates, or cancel. Treat it like a password: never list it, never put it in logs or URLs
that others can see. (Add API throttling, e.g. DRF `AnonRateThrottle`, because anyone can send requests: responders can
close pranks with the **false alarm** status.)

## What we keep, and for how long

| Kept | Why |
|---|---|
| message text (typed, or the voice **transcript**; the audio itself is not stored) | so responders understand the emergency |
| category (suggested + confirmed) | dispatch + measuring how often the suggestion was right |
| latest position + position history while the request is open | live tracking |
| status, timestamps, dispatches, status events | response-time statistics |

`python manage.py scrub_old_requests --days 30` (run it daily with Windows Task Scheduler or cron) erases, for finished
requests older than 30 days: the message text, the whole location history, and rounds the stored position to about 1 km.
Category, status and timestamps stay, so statistics keep working. Open (unfinished) requests are never touched.

## Rules enforced by the database itself

* Latitude is -90..90 and longitude is -180..180 on facilities, requests and location updates.
* `Facility.place_id` and `Facility.facility_code` are unique (but may be empty). `User.phone` is unique (but may be empty).
* A facility cannot be assigned twice to the same request; a facility that has dispatch history cannot be deleted
  (set `is_active = False` instead).
* Status changes and location updates go **only** through `emergencies/services.py` (`create_request`, `record_location`,
  `change_request_status`, `cancel_by_requester`, `mark_false_alarm`, `assign_facility`, `change_dispatch_status`).
  They refuse illegal jumps (e.g. `pending` -> `completed`), refuse location updates on finished requests, and write a
  `StatusEvent` in the same transaction.
* A test (`PrivacyByDesignTests`) fails if anyone adds a personal-identifier column (phone, e-mail, user, IP...) to a request.

## Which facilities does the API show?

`hospitals/repositories.py` returns only facilities that are `is_active` and, unless `SHOW_UNVERIFIED_FACILITIES=true`
is set in `.env`, `is_verified`. Imported rows are `is_verified = True` only when their data file says
`location_verification == cross_verified`. Review the rest in `/admin/` and tick **verified**.

## Setup in 8 commands (after installing PostgreSQL and creating the database, see `scripts/create_postgres_db.sql`)

```
copy .env.example .env                       # then edit the values
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py import_facilities data\emergency_facilities.csv --dry-run
python manage.py import_facilities data\emergency_facilities.csv
python manage.py runserver                   # API: /api/v1/hospitals/nearby/   admin: /admin/
```

Optional demo staff logins and one sample anonymous emergency: `python manage.py seed_demo_data` (never on a real database).
Erase old finished requests: `python manage.py scrub_old_requests --days 30` (schedule it daily).
Tests: `python manage.py test` (needs the `CREATEDB` permission from the SQL script).

## Data sources and licensing - READ BEFORE PUBLISHING ANYTHING

The facility data collected so far came from the Google Places API. Google's *Maps Platform Service Specific Terms*
(version retrieved when this was written) say, for the Places API:

* the Google `place_id` may be cached indefinitely;
* latitude/longitude may only be cached **temporarily, for up to 30 consecutive days**, then must be deleted;
* Places content must not be used together with a **non-Google map** (this project displays maps with Leaflet/OpenStreetMap).

The main Google Maps Platform Terms of Service also restrict copying and storing Maps content. We are not lawyers:
**read the current terms and discuss them with your supervisor.** Practical consequences for this repository:

* Do **not** commit CSV exports of Google data. `data/*` is git-ignored on purpose; share files privately.
* Every facility stores `source` and `source_retrieved_at`, so Google-derived rows can be found, refreshed or removed:
  `Facility.objects.filter(source="google_places")`.
* Treat Google-derived rows as **leads to verify**, not final data. The long-term plan is to replace them with data we may
  keep: OpenStreetMap (ODbL licence, needs attribution), official lists (ministry, GAHAR) and facilities verified and entered
  by the team (`source = manual` / `official`). The `is_verified` workflow in `/admin/` supports exactly this.
