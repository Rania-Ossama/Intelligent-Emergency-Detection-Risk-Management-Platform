# Waypoint frontend implementation

This React/Vite frontend uses the existing Frontend branch architecture and the supplied `waypoint-about (1)(1).html` prototype as the UI reference. It keeps the original responsive cream, plum and rust theme, the navbar-only main workflow entry points, and English/Arabic text.

## Run on the existing cloned repository

Extract the ZIP into the **repository root** (the folder containing `frontend`). It contains a top-level `frontend` folder. Existing installed `node_modules` and `.git` are not included or replaced. If you have other uncommitted frontend changes, review or back them up before overwriting the files. Then from the `frontend` folder:

```powershell
npm run dev
```

Open the URL printed by Vite (usually http://localhost:5173). If dependencies are missing, run `npm ci` first. Keep the original dependency versions and use a compatible Node version (the lockfile's React Router package requires Node >= 22.22.0). The original package.json and package-lock.json are unchanged.

## Pages and architecture

- `/`: home/overview, quick emergency dialer links.
- `/find`: browser geolocation, manual coordinates, sample area selection, distance-sorted sample hospitals, illustrative map.
- `/find/hospital/A` (or B, C): sample hospital details, illustrative route and external real-hospital search link.
- `/request`: description (text or browser audio/transcript), category selection, location confirmation, demo result. Categories are Road accident, Fire emergency and Medical emergency.
- `src/components`: shared buttons, SVG icons, navigation and illustrative map.
- `src/context`: shared language and confirmed hospital search location.
- `src/features`: separate home, find, and request pages and components.
- `src/hooks/useGeolocation.js`: browser GPS and permission handling.
- `src/features/request/hooks/useVoiceRecorder.js`: local recording, playback, optional browser speech recognition, cleanup.
- `src/services/hospitalService.js`: demo hospital lookup and distance ordering; future Django adapter boundary.
- `src/services/emergencyService.js`: demo keyword classification; future Django adapter boundary.
- `src/mocks/hospitals.js`: three explicitly fictional hospital records and sample areas.
- `src/constants/translations.js`: English/Arabic UI text from the supplied HTML.
- `src/styles/globals.css`: supplied prototype styles and small React accessibility/layout refinements.

## Local verification

```powershell
node scripts/check-demo.mjs
npm run build
npm run lint
```

The dependency-independent logic tests, JavaScript/JSX parsing/transpilation and local import-resolution checks passed during preparation. A full Vite build, ESLint run and browser tests could not be completed in the preparation environment: its dependency installation failed and its Node version was below the locked React Router requirement. Complete them on the user's working Windows environment before committing.

Manual smoke test:
1. Home page opens with original palette. Switch Arabic/English and verify mobile layout.
2. Find hospital: choose Dokki sample; Hospital A should be nearest. Open the sample route and return to the list. Try manual coordinates and geolocation permission denial.
3. Request help: type `There is a fire`, analyze, confirm Fire emergency, type a sample address, and submit a demo request. Verify the result explicitly states no emergency service was dispatched.
4. Restart and choose a category manually. Try empty fields and text with conflicting emergency categories. Verify back navigation.
5. Try voice recording with microphone permission in a supported browser on localhost. Playback and an editable transcript should be available; speech recognition may be unavailable and can use a browser provider. Type manually when needed.
6. Do not activate the telephone links just to test them. Inspect their tel destinations instead.

## Integration boundaries and limitations

This is a frontend demonstration, not an operational emergency service. The hospital records, distances to those sample points, illustrative map positions, example routes, keyword categorization and request completion are not validated real-world results. A textual address alone cannot produce coordinates (no geocoding service is connected). Direct call links were retained from the provided HTML; verify the numbers with relevant authorities before production use. No live dispatch, emergency request storage, real route calculation, hospital directory, Django API, or AI model has been connected. Browser location and audio data are kept in memory/local browser resources; optional speech recognition may use the browser provider, and an explicit click on the external Maps link shares the search location with that service. Do not use personal emergency data for demonstrations.

When the backend is available, agree on actual endpoint URLs, HTTP methods, request/response fields, error responses and authentication/CORS policy. Replace the demo adapters with real implementations, then connect approved real hospital/map/dispatch integrations. Keep demo messaging until end-to-end validation and authorization are complete.
