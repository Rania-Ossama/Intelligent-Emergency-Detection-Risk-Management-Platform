# Emergency Management System | Frontend

React frontend for a graduation project designed to provide a simple, responsive interface for locating nearby hospitals and requesting emergency assistance.

**Current development stage:** Initial frontend architecture and project setup. The feature folders and initial page files are prepared for team development. The complete user interface and emergency workflows are not implemented yet. This repository is a development scaffold, not a live emergency service.

## Table of contents

- [Project scope](#1-project-scope)
- [System requirements](#2-system-requirements)
- [Technology stack and dependencies](#3-technology-stack-and-dependencies)
- [Installation and setup](#4-installation-and-setup)
- [Running the project](#5-running-the-project)
- [Available commands](#6-available-commands)
- [Frontend architecture](#7-frontend-architecture)
- [Directory responsibilities](#8-directory-responsibilities)
- [Development guidelines](#9-development-guidelines)
- [Git and team collaboration](#10-git-and-team-collaboration)
- [Troubleshooting](#11-troubleshooting)
- [Development status](#12-development-status)
- [References](#13-references)

## 1. Project scope

The planned website contains three main features:

- **Home:** Introduce the system and provide clear access to the Find and Request journeys.
- **Find:** Obtain the user's location, display nearby hospitals and hospital details, and show navigation routes on a map.
- **Request:** Accept a text or voice emergency description, display a suggested emergency category (Road Accident, Fire or Medical), and allow the user to confirm their request and location.

The planned interface should be responsive, accessible, clear and easy to use on desktop, tablet and mobile browsers.

## 2. System requirements

Install the following before running the project:

| Requirement | Description | Download |
| --- | --- | --- |
| Node.js | Use a supported LTS release that satisfies Vite and the project's dependencies. Node.js 24 LTS is recommended if compatible with the checked-in packages. | [Node.js](https://nodejs.org/en/download) |
| npm | JavaScript package manager included with Node.js. | [npm documentation](https://docs.npmjs.com/) |
| Git | Required for cloning the repository and collaborating with the team. | [Git](https://git-scm.com/downloads) |
| Visual Studio Code | Recommended code editor; other editors can also be used. | [VS Code](https://code.visualstudio.com/download) |
| Modern web browser | Chrome, Edge, Firefox or Safari. | |
| Internet connection | Required for cloning and downloading dependencies on first setup. | |

Windows, macOS and Linux can be used. The examples below use terminal commands supported by PowerShell and common shells unless stated otherwise.

The Vite getting-started documentation specifies Node.js 20.19+ or 22.12+ as its compatibility baseline; individual templates or dependencies may impose additional constraints. Prefer a supported LTS version and follow any engine requirements reported by npm.

### Verify the installation

Open a terminal and run:

```bash
node --version
npm --version
git --version
```

Each command should print a version number. Restart your terminal after installing software if the command is not recognized.

## 3. Technology stack and dependencies

| Technology / package | Purpose |
| --- | --- |
| React (`react`, `react-dom`) | Component-based user interface and browser rendering. |
| Vite (`vite`, `@vitejs/plugin-react` or template equivalent) | Development server, fast refresh and production build. |
| JavaScript (JSX) | Application logic and React component markup. |
| CSS | Global styles, feature styling and responsive layouts. |
| React Router (`react-router`) | Client-side navigation between pages. |
| Axios (`axios`) | HTTP requests. |
| Leaflet (`leaflet`) | Interactive map rendering. |
| React Leaflet (`react-leaflet`) | React components for Leaflet maps. |
| Lucide React (`lucide-react`) | Reusable interface icons. |
| ESLint (`eslint`) | Static analysis and code quality checks. |

The browser's Geolocation API and MediaRecorder API are planned for location access and voice recording. They are built into supported browsers and do not require separate npm packages. They will be used when their features are implemented.

The exact dependency versions are defined in `package.json` and `package-lock.json`. Do not install arbitrary latest versions over the existing project dependencies. The libraries above reflect the agreed setup; check the repository manifest for the authoritative installed package list.

## 4. Installation and setup

### Step 1: Clone the repository

Open the GitHub repository, select **Code**, and copy its HTTPS URL. Open PowerShell or another terminal in the directory where you want the project to be stored.

Replace `YOUR_REPOSITORY_URL` with the copied URL and run:

```bash
git clone YOUR_REPOSITORY_URL frontend
cd frontend
```

The command names the local clone `frontend`. If you already downloaded or cloned the project, open its existing directory instead. Do not run `npm create vite` again.

If the repository is private, sign in to GitHub and ensure you have been granted access.

### Step 2: Open the project in VS Code

```bash
code .
```

If the command is unavailable, open VS Code manually and select **File > Open Folder**, then select the project directory.

### Step 3: Open the integrated terminal

In VS Code, choose **Terminal > New Terminal**. Ensure the terminal is in the project directory containing `package.json`, `package-lock.json` and `vite.config.js`.

On Windows, you can check the files using:

```powershell
Get-ChildItem -Force
```

### Step 4: Install project dependencies

For a fresh clone with a committed `package-lock.json`, use:

```bash
npm ci
```

This installs the locked dependency versions and does not modify the manifest or lockfile. The first installation may take several minutes depending on your connection.

If the repository does not yet contain a lockfile, use:

```bash
npm install
```

Normally, team members do not need to install individual libraries manually. npm reads the existing project manifest and creates `node_modules/` automatically. Do not commit `node_modules/` to Git.

To review the installed top-level packages:

```bash
npm ls --depth=0
```

## 5. Running the project

### Start the development server

From the project root, run:

```bash
npm run dev
```

Vite will print a local development URL, normally:

```text
http://localhost:5173/
```

Open the URL printed in your terminal in a web browser. If port 5173 is occupied, Vite may select a different port; use the displayed URL.

At the current architecture stage, expect a temporary setup screen or placeholder page, rather than the final interface. Initial page and routing files exist; their wiring and contents should be checked in the source before assuming additional URLs are active.

Keep the terminal running while developing. Vite automatically updates the browser when source files change.

To stop the server, press `Ctrl + C` in the terminal. To run the project again later, open the project directory and run `npm run dev`. You do not need to reinstall packages every time.

## 6. Available commands

| Command | Purpose |
| --- | --- |
| `npm ci` | Reinstall dependencies using the committed lockfile. |
| `npm install` | Install dependencies and update the lockfile when necessary. |
| `npm run dev` | Start the local development server. |
| `npm run build` | Generate a production build in `dist/` (default Vite output). |
| `npm run preview` | Preview the generated production build locally. |
| `npm run lint` | Run ESLint checks. |
| `npm run` | List the scripts actually available in `package.json`. |
| `npm ls --depth=0` | Display installed top-level dependencies. |

The script definitions in `package.json` are authoritative. The table describes the standard Vite React scripts expected for this setup.

### Check code quality and build

Run these before submitting changes:

```bash
npm run lint
npm run build
```

To inspect a successful production build locally:

```bash
npm run preview
```

Open the preview URL shown in the terminal. A preview server is for local verification, not production hosting.

## 7. Frontend architecture

The project uses a **feature-based, component-driven architecture**. Each major feature owns its pages and feature-specific components, styles and hooks. Shared resources are placed outside individual features to support reuse and consistent development.

The following structure reflects the current source tree and expected Vite project files. Empty directories are preserved with `.gitkeep` placeholder files, omitted here for readability.

```text
frontend/
├── public/
├── src/
│   ├── assets/
│   │   ├── fonts/
│   │   ├── icons/
│   │   └── images/
│   ├── components/
│   │   ├── common/
│   │   ├── map/
│   │   └── navigation/
│   ├── constants/
│   ├── context/
│   ├── features/
│   │   ├── find/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   ├── pages/
│   │   │   │   └── FindPage.jsx
│   │   │   └── styles/
│   │   ├── home/
│   │   │   ├── components/
│   │   │   ├── pages/
│   │   │   │   └── HomePage.jsx
│   │   │   └── styles/
│   │   └── request/
│   │       ├── components/
│   │       ├── hooks/
│   │       ├── pages/
│   │       │   └── RequestPage.jsx
│   │       └── styles/
│   ├── hooks/
│   ├── layouts/
│   ├── mocks/
│   ├── routes/
│   │   ├── AppRoutes.jsx
│   │   └── NotFoundPage.jsx
│   ├── services/
│   ├── styles/
│   │   └── globals.css
│   ├── utils/
│   ├── App.jsx
│   └── main.jsx
├── .gitignore
├── eslint.config.js
├── index.html
├── package.json
├── package-lock.json
├── README.md
└── vite.config.js
```

Images currently located directly under `assets/` may be moved to the appropriate asset subfolder as the design is developed. Generated directories such as `node_modules/` and `dist/` are intentionally not included in the diagram.

## 8. Directory responsibilities

| Directory / file | Responsibility |
| --- | --- |
| `public/` | Static files served without import processing. |
| `src/assets/` | Images, fonts, illustrations and icons imported by the application. |
| `src/components/common/` | Shared buttons, dialogs, loaders and other generic UI elements. |
| `src/components/navigation/` | Shared navigation and footer components. |
| `src/components/map/` | Reusable map UI, markers and route visualization. |
| `src/constants/` | Fixed application values and category definitions. |
| `src/context/` | State that needs to be shared across multiple components or pages. |
| `src/features/home/` | Homepage-specific pages, components and styles. |
| `src/features/find/` | Hospital search, results and map-related feature UI. |
| `src/features/request/` | Emergency description, category selection and confirmation UI. |
| `src/hooks/` | Shared custom React hooks. |
| `src/layouts/` | Shared page layouts and common page structure. |
| `src/mocks/` | Sample data for interface development and testing. |
| `src/routes/` | Route declarations and not-found handling. |
| `src/services/` | Reusable HTTP and data-access functions. |
| `src/styles/` | Global styling, design tokens and typography. |
| `src/utils/` | Pure helper functions, formatting and validation. |
| `src/App.jsx` | Root application component. |
| `src/main.jsx` | React entry point, application providers and global style imports. |
| `index.html` | HTML entry document. |
| `package.json` | Project dependencies, metadata and npm scripts. |
| `package-lock.json` | Locked dependency versions for reproducible installations. |
| `vite.config.js` | Vite configuration. |
| `eslint.config.js` | ESLint rules and configuration. |
| `.gitignore` | Files and directories excluded from version control. |
| `.gitkeep` | Empty placeholder used to preserve otherwise empty directories in Git. |

## 9. Development guidelines

- Use PascalCase for React components and pages (e.g. `HospitalCard.jsx`).
- Use camelCase for functions and custom hooks; hook names start with `use` (e.g. `useGeolocation.js`).
- Use lowercase directory names consistently to avoid case-sensitive import issues.
- Keep feature-specific code in its own feature folder. Move components into the shared directory only when they are genuinely reusable.
- Use CSS Modules or scoped styles for feature-specific styling and `globals.css` for shared styles.
- Use local React state by default. Introduce Context only when state needs to be shared.
- Prefer React Router links for internal navigation when routes are implemented.
- Use meaningful component names, accessible labels, keyboard navigation and responsive layouts.
- Provide visible loading, empty, error and permission-denied states when implementing features.
- Never present mock emergency data or simulated request confirmations as real emergency assistance.
- Keep private information out of source files and version control.
- Remove a `.gitkeep` file when its directory contains real tracked files if it is no longer needed.
- Avoid unrelated refactors or dependency updates in feature branches.

Location and microphone features will require browser permissions and a secure context (HTTPS or a browser-trusted localhost origin) when implemented. Handle permission denial gracefully.

## 10. Git and team collaboration

### Start a new task

Update the local main branch before creating a feature branch:

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/home-page
```

Use a branch name appropriate to your assigned task, for example `feature/find-hospitals`, `feature/request-ui` or `fix/responsive-navigation`.

### Save and upload changes

After testing your changes:

```bash
git status
git add .
git diff --cached
git commit -m "Implement homepage structure"
git push -u origin feature/home-page
```

Adjust the commit message and branch name to match your actual work. Then open a pull request on GitHub and request a teammate's review before merging. Do not commit directly to `main` unless the team has explicitly agreed to that workflow.

### Files to keep out of Git

Ensure `.gitignore` contains rules for generated dependencies, build output and private local configuration, while retaining the default Vite rules:

```gitignore
node_modules/
dist/
.env
.env.*
!.env.example
```

Commit source files, `package.json`, `package-lock.json`, documentation and `.gitkeep` files where needed. Commit manifest and lockfile together whenever dependencies change intentionally.

## 11. Troubleshooting

| Problem | Suggested solution |
| --- | --- |
| `node` or `npm` is not recognized | Install Node.js, restart VS Code and verify the version commands again. |
| `git` is not recognized | Install Git and restart your terminal. |
| PowerShell blocks `npm.ps1` | Try `npm.cmd ci` or `npm.cmd run dev`, or use Command Prompt. Follow organizational security policies; do not disable execution restrictions globally. |
| npm cannot find `package.json` | Navigate to the project root before running npm commands. |
| `npm ci` reports an out-of-sync lockfile | Ask the maintainer to reconcile `package.json` and `package-lock.json`. Do not delete the shared lockfile as a first step. |
| Module not found | Install the locked dependencies, check the file path and filename casing, and confirm the dependency is listed in `package.json`. |
| Port 5173 is already in use | Open the alternative URL shown by Vite, or stop the other development server. |
| Browser displays an error or blank screen | Check the terminal and browser developer console for the first error; inspect component imports and global CSS paths. |
| `npm run lint` fails | Read the reported filename and line number, correct the issue and rerun lint. |
| `npm run build` fails | Inspect the build error and resolve it before opening a pull request. |
| Empty folders do not appear on GitHub | Check that `.gitkeep` files were staged and committed. Git does not track empty directories. |
| Cannot clone a private repository | Verify the repository URL, GitHub authentication and access permissions. |
| Location or microphone permission is denied | Check site permissions and secure-context requirements; provide a clear manual fallback when developing the feature. |

## 12. Development status

- [x] React project initialized with Vite.
- [x] Feature-based folder architecture created.
- [x] Empty folders preserved using `.gitkeep` files.
- [x] Global CSS foundation created.
- [x] Initial Home, Find and Request page files created.
- [x] Initial route files created.
- [ ] Verify route wiring and complete navigation implementation.
- [ ] Implement shared layouts and reusable UI components.
- [ ] Implement responsive homepage.
- [ ] Implement Find feature interface.
- [ ] Implement Request feature interface.
- [ ] Complete functionality and accessibility testing.

The initial directory structure is prepared for development. Run lint and build checks on your local clone to verify the current code before starting a feature.

## 13. References

- [React documentation](https://react.dev/)
- [Thinking in React](https://react.dev/learn/thinking-in-react)
- [Vite getting started](https://vite.dev/guide/)
- [Vite production build](https://vite.dev/guide/build)
- [npm clean install](https://docs.npmjs.com/cli/commands/npm-ci/)
- [React Router documentation](https://reactrouter.com/)
- [Axios documentation](https://axios-http.com/docs/intro)
- [Leaflet documentation](https://leafletjs.com/reference.html)
- [React Leaflet documentation](https://react-leaflet.js.org/)
- [Lucide React documentation](https://lucide.dev/guide/packages/lucide-react)
- [ESLint documentation](https://eslint.org/docs/latest/use/getting-started)
- [Git documentation](https://git-scm.com/doc)
- [GitHub: Cloning a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)
- [MDN: Geolocation API](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API)
- [MDN: MediaRecorder API](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder)
