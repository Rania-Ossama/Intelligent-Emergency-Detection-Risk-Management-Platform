I have prepared the Django backend for the Find Nearby Hospital feature.

The backend includes location validation, hospital distance calculation using the Haversine formula, nearby hospital search, hospital details, and driving route integration using OSRM.

Available APIs:

- GET `/` — Home services.
- POST `/api/v1/locations/validate/` — Validate user coordinates.
- POST `/api/v1/hospitals/nearby/` — Retrieve nearby hospitals sorted by distance.
- GET `/api/v1/hospitals/{id}/` — Retrieve hospital details.
- POST `/api/v1/locations/directions/` — Retrieve the driving route to a selected hospital.

For the database, I am currently using mock hospital data through a repository layer. You need to create the hospital model and update repositories.py to retrieve verified hospital records from the database.

Required hospital fields: id, name, address, latitude, longitude, and phone.

The Directions API receives the user's latitude, longitude, and hospital ID. It returns the driving distance, estimated duration, route geometry, and navigation maneuver data.



## Database (PostgreSQL)

The backend now stores facilities, users and emergency requests in a database. See **[docs/DATABASE.md](docs/DATABASE.md)**
for the schema, rules, setup commands, and the data-licensing note (important before pushing any data files).

Quick start:

1. Install PostgreSQL, run `scripts/create_postgres_db.sql` once, copy `.env.example` to `.env` and fill it in.
2. `pip install -r requirements.txt`, then `python manage.py migrate`.
3. `python manage.py createsuperuser`, then `python manage.py import_facilities data/<your file>.csv`.
4. `python manage.py test`

Leaving `DB_NAME` empty in `.env` falls back to a local SQLite file, so the project still runs without PostgreSQL.
