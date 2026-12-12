# Unified Backend & Frontend API Contract (`api-integration`)

Base URL (local development): `http://localhost:8000`
API Prefix: `/api/v1`

## 1. Quick Local Run Commands

### Backend (Django 5.2 + DRF)
```bash
cd Backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

### Frontend (React + Vite)
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

---

## 2. Authentication & User Roles (`/api/v1/auth/`)

- **Roles:** `emergency_requester`, `emergency_provider`
- **Provider Types (required if role is `emergency_provider`):** `ambulance`, `hospital`, `fire_department`, `police`, `other`
- **Header for protected endpoints:** `Authorization: Token <token>`

| Method | Endpoint | Body / Params | Response Status |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register/` | `{username, email, password, first_name, last_name, role, provider_type, organization_name, phone}` | `201` (`{token, user}`) |
| `POST` | `/api/v1/auth/login/` | `{identifier, password}` (`identifier` accepts username or email) | `200` (`{token, user}`) |
| `POST` | `/api/v1/auth/logout/` | *(Auth Token header)* | `200` |
| `GET` | `/api/v1/auth/me/` | *(Auth Token header)* | `200` (`{user}`) |

---

## 3. Emergency Reporting (`/api/v1/emergencies/`)

| Method | Endpoint | Body / Params | Response Status |
| --- | --- | --- | --- |
| `POST` | `/api/v1/emergencies/reports/` | **Text (JSON):** `{input_method: "text", description, latitude?, longitude?, address?, location_source?}`<br>**Voice (multipart/form-data):** `input_method="voice"`, `audio_file`, `transcript?`, `latitude?`, `longitude?`, `address?`, `location_source?`, `language?` | `201` (`{report}`) |
| `GET` | `/api/v1/emergencies/reports/` | Optional query params: `?case_status=...&incident_type=...&severity=...` | `200` (`{count, reports}`) |
| `GET` | `/api/v1/emergencies/reports/<uuid:public_id>/` | Path UUID | `200` (`{report}` including `status_history`) |
| `PATCH` | `/api/v1/emergencies/reports/<uuid:public_id>/status/` | `{status, message?, actor_type?}` | `200` (`{report}`) |
| `POST` | `/api/v1/emergencies/transcribe/` | `multipart/form-data`: `audio_file`, `language?` | `200` (`{transcript, detected_language, duration_seconds}`) or `503` if STT engine unavailable |

---

## 4. Hospitals & Routing (`/api/v1/hospitals/` & `/api/v1/locations/`)

| Method | Endpoint | Body / Params | Response Status |
| --- | --- | --- | --- |
| `GET` | `/` | None | `200` (Service health & available workflows) |
| `POST` | `/api/v1/locations/validate/` | `{latitude, longitude}` | `200` (`{location}`) |
| `POST` | `/api/v1/hospitals/nearby/` | `{latitude, longitude, radius_km?}` | `200` (`{count, hospitals}`) |
| `GET` | `/api/v1/hospitals/<int:hospital_id>/` | Path ID | `200` (`{hospital}`) |
| `POST` | `/api/v1/locations/directions/` | `{latitude, longitude, hospital_id}` | `200` (Driving distance, duration, OSRM geometry) |
