# Intelligent Emergency Detection and Risk Management Platform (Waypoint)

Full-stack emergency assistance platform unifying a Django REST Framework backend (`Backend/`) and a bilingual English/Arabic React + Vite frontend (`frontend/`).

## Repository Structure

- `Backend/`: Django 5 + DRF API unifying `core`, `hospitals`, `locations`, `integrations`, `emergencies`, and `accounts`.
- `frontend/`: Waypoint React + Vite web application connected to the Django REST API.
- `API_CONTRACT.md`: Full REST endpoint reference, request/response schemas, and status codes.
- `.gitignore`: Ignores local SQLite databases, media uploads, Python caches, `node_modules`, and build artifacts.

---

## How to Run the Website Locally

### 1. Start the Django Backend

```bash
cd Backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

The API will be available at `http://127.0.0.1:8000/api/v1/`.

### 2. Start the React Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. (`frontend/.env` and `frontend/.env.example` are preconfigured with `VITE_API_BASE_URL=http://localhost:8000/api/v1`.)

---

## How to Use the Website

1. **Home (`/`)**:
   - Overview of Waypoint, quick emergency dialer links (`123` Ambulance, `180` Fire, `122` Police, `112` Emergency), and English/Arabic language toggle (`RTL`/`LTR`) in the navbar.
2. **Find a Hospital (`/find` and `/find/hospital/:hospitalId`)**:
   - Click **Use my current location**, enter coordinates manually (for example `30.038, 31.211`), or choose a sample area (`Dokki`, `Maadi`, `Nasr City`).
   - The frontend calls `POST /api/v1/hospitals/nearby/` and displays hospitals sorted by distance.
   - Click **View sample route** on any hospital card to open `/find/hospital/:hospitalId`, which calls `GET /api/v1/hospitals/<id>/` and `POST /api/v1/locations/directions/` (live OSRM driving route) to show distance and estimated travel time.
3. **Request Emergency Help (`/request`)**:
   - **Step 1 (Describe):** Enter a text description or switch to **Voice** to record audio from your microphone.
   - **Step 2 (Category):** Review the suggested emergency category (`fire`, `accident`, or `medical`) or choose one directly.
   - **Step 3 (Location):** Use GPS or enter a street address/coordinates, then click **Submit emergency report**.
   - **Step 4 (Result):** The report (text or multipart audio) is saved via `POST /api/v1/emergencies/reports/`, and the page displays the returned `public_id` reference and `case_status`.
4. **Account (`/account`)**:
   - Register as an `emergency_requester` or `emergency_provider` (`POST /api/v1/auth/register/`), log in (`POST /api/v1/auth/login/`), view your active session (`GET /api/v1/auth/me/`), or log out (`POST /api/v1/auth/logout/`).

---

## Yousef's API Development and Integration Parts

### Backend Unification, Auth, and Emergency REST API

- `Backend/config/settings.py`: Unified installed apps, CORS settings (`localhost:5173`, `127.0.0.1:5173`), DRF token authentication, media paths, and OSRM configuration.
- `Backend/config/urls.py`: Mounted all API routes under `/api/v1/` (`auth/`, `locations/`, `hospitals/`, `emergencies/`).
- `Backend/requirements.txt`: Backend Python dependencies (`Django`, `djangorestframework`, `django-cors-headers`, `requests`).
- `Backend/accounts/` (`models.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py`, `tests.py`, `migrations/0001_initial.py`): Token-based authentication and `UserProfile` roles (`emergency_requester`, `emergency_provider`).
- `Backend/emergencies/serializers.py`, `Backend/emergencies/views.py`, `Backend/emergencies/urls.py`, `Backend/emergencies/tests.py`: REST endpoints for submitting text/voice emergency reports, listing/retrieving reports, updating case status, and audio transcription.
- `Backend/emergencies/strategies/speech_to_text/faster_whisper_strategy.py`: Lazy loading for `faster_whisper` so the server starts without requiring local GPU/STT weights.
- `API_CONTRACT.md`: Endpoint documentation shared with the frontend and database teams.

### Frontend API Client and Integration Layer

- `frontend/.env.example`: Environment variable template for `VITE_API_BASE_URL`.
- `frontend/src/services/apiClient.js`: Shared Axios instance, DRF `Token` header interceptor, and error normalization.
- `frontend/src/services/authService.js`: Auth API calls (`registerAccount`, `loginAccount`, `logoutAccount`, `getCurrentUser`).
- `frontend/src/services/hospitalsService.js`: Hospital API calls (`getNearbyHospitals`, `getHospitalDetails`).
- `frontend/src/services/locationsService.js`: Location and OSRM directions API calls (`validateLocation`, `getHospitalDirections`).
- `frontend/src/services/emergenciesService.js`: Emergency report API calls (`submitTextEmergencyReport`, `submitVoiceEmergencyReport`, `transcribeEmergencyAudio`, `listEmergencyReports`, `getEmergencyReport`, `updateEmergencyStatus`).
- `frontend/src/services/index.js`: Barrel exports for API services.
- `frontend/src/services/hospitalService.js` and `frontend/src/services/emergencyService.js`: Adapters connecting Dalia's UI components to the live Django endpoints while keeping offline demo checks working.
- `frontend/src/features/account/pages/AccountPage.jsx`: Sign Up, Log In, and profile view wired to `authService.js`.
- `frontend/src/context/WaypointProvider.jsx`, `frontend/src/components/navigation/Navbar.jsx`, `frontend/src/routes/AppRoutes.jsx`, `frontend/src/constants/translations.js`: Auth state, `/account` route, and bilingual EN/AR labels.
- `frontend/src/features/find/pages/FindPage.jsx`, `frontend/src/features/find/pages/HospitalDetailsPage.jsx`, `frontend/src/features/find/components/HospitalResults.jsx`: Wired hospital search and OSRM route details.
- `frontend/src/features/request/pages/RequestPage.jsx`, `frontend/src/features/request/components/DescribeStep.jsx`, `frontend/src/features/request/components/LocationStep.jsx`, `frontend/src/features/request/components/ResultStep.jsx`, `frontend/src/features/request/hooks/useVoiceRecorder.js`: Wired audio recording, submission, and report reference display.

---

## Verification Commands

```bash
# backend
cd Backend
python manage.py check
python manage.py test

# frontend
cd frontend
node scripts/check-demo.mjs
npm run lint
npm run build
```
