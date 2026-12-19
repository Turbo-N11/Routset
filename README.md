# Routset

**Know what you actually keep.**

Routset is a voice-first mandi advisor for small and marginal farmers across India. It ranks mandis by the money a farmer takes home — after transport, mandi charges and spoilage — instead of the price on the board.

Built for the **ADAPTIX 2026 Open Innovation Hackathon (Round 1 → working prototype)**.

<p align="center">
  <img src="docs/screenshots/desktop-home.png" alt="Routset home page with one-line capture and today's live snapshot" width="100%">
</p>

## Screenshots

<p align="center">
  <img src="docs/screenshots/desktop-results.png" alt="Routset desktop take-home ranking with ranked mandi cards and cost breakdown" width="100%">
</p>

<p align="center">
  <img src="docs/screenshots/mobile-home.png" alt="Routset mobile home page" width="32%">
  &nbsp;
  <img src="docs/screenshots/mobile-results.png" alt="Routset mobile results with ranked mandi card" width="32%">
</p>

## What works

- **Voice input + typed input** in **English, Hindi and Marathi** (including romanised Hindi/Marathi such as `2 quintal tamatar shirur`).
- **One-line capture**: say or type `2 quintal tomato in Shirur`; Routset extracts crop, quantity and village, fills the confirmation form and ranks mandis.
- **Direct form entry**: pick crop, quantity/unit, village and transport rate, then compare.
- **Pan-India coverage**: live Agmarknet prices across India, with a bundled directory of ~2,900 mandis across 30 states and 597 districts for place resolution.
- **Take-home ranking**: top 3 mandi cards with:
  - take-home per quintal and total for your lot,
  - listed price, price range and price date,
  - spoilage, transport and mandi charges breakdown,
  - a payout strip showing kept money vs deductions,
  - a "listed price ≠ take-home" insight when the highest board price is not the best net return.
- **All-mandi table** for transparency across every mandi with a price for the selected crop (15 in demo mode, reporting mandis in live mode).
- **Spoken answers**: the result is read aloud automatically (toggle in the header), with per-card "Read this mandi" and summary "Read answer" buttons. Routset generates WAV audio on the server with `espeak-ng` in English, Hindi or Marathi (cached in `backend/.cache/speech/`) and falls back to browser Web Speech synthesis if server audio is unavailable. Speech works on desktop and mobile browsers after the first tap/click unlocks audio.
- **Trilingual interface** with live language switching; existing results and spoken answer update to the chosen language.
- **Mobile-friendly layout**: responsive single-column breakpoints, 16px form inputs to avoid iOS focus zoom, touch-sized controls, safe-area padding, and horizontally scrollable mandi table.
- **Cost assumptions control**: transport rate is editable and shown in the calculation notes.
- **Transparent live/demo state**: the UI clearly labels **Live Agmarknet** vs **Demo snapshot**, with price date and data attribution.

## Tech stack

| Layer | Choice |
| --- | --- |
| Backend | Python, FastAPI, Pydantic |
| Frontend | React 19, TypeScript, Vite |
| Speech | Server-side `espeak-ng` WAV synthesis (`en` / `hi` / `mr`) with browser Web Speech API fallback; `SpeechRecognition` for voice input |
| Data | Live Agmarknet daily prices via data.gov.in (with bundled demo fallback) |
| Deployment | Docker (Node frontend build + Python runtime with `espeak-ng`), Render Blueprint |
| Tests | pytest + FastAPI TestClient |

The production build is served directly by FastAPI as a single process.

## Quick start

Requires Python 3.11+, Node.js 20+ and (for server-side speech) `espeak-ng`.

```bash
# Debian/Ubuntu: optional but recommended for spoken answers
sudo apt install espeak-ng

cd Routset
./start.sh
```

Then open **http://localhost:8000**.

`start.sh` installs missing Python/npm dependencies, builds the React app and starts FastAPI. To set a different port: `PORT=8080 ./start.sh`.

Without `espeak-ng`, `/api/speech` returns 503 and the frontend falls back to the browser's Web Speech voices.

### Enable live mandi prices

1. Create a free account at [data.gov.in](https://data.gov.in) and copy your API key from **My Account → API key**.
2. Create `.env` from `.env.example` and set:
   ```bash
   DATA_GOV_API_KEY=your_key_here
   ```
3. Start with `./start.sh` (it loads `.env` automatically) or export `DATA_GOV_API_KEY` before running `uvicorn`.

With a key set, Routset fetches today's all-India arrivals for tomato, onion and potato from the Agmarknet resource on data.gov.in. The UI switches to the green **Live Agmarknet** chip and shows the latest price date. Without a key — or if the fetch fails — it falls back to the clearly labelled demo snapshot. Live snapshots are cached for 3 hours in `backend/.cache/live_prices.json` (gitignored). To force a refresh while the server is running:

```bash
curl -X POST http://localhost:8000/api/prices/refresh
```

### Manual setup

```bash
# Backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# Frontend
cd frontend
npm ci
npm run build
cd ..

# Run single-process app (serves frontend/dist)
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

### Development mode (hot reload)

Terminal 1 — API:

```bash
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Terminal 2 — Vite dev server with `/api` proxy:

```bash
cd frontend
npm run dev
```

Open **http://localhost:5173**.

### Tests

```bash
python3 -m pytest -q backend/tests
```

### Docker

```bash
docker build -t routset .
docker run --rm -p 8000:8000 --env-file .env routset
```

The image builds the React frontend in a Node stage, then installs `espeak-ng` and the Python dependencies in a slim runtime stage. The container listens on `$PORT` (default `8000`).

## Deploy to Render

The repository includes `render.yaml`, `Dockerfile` and `.dockerignore`, so Render can build and host the complete app (API + frontend + server speech) as one free Docker web service.

### 1. Push to GitHub

Create a new empty repository on GitHub first, then from the project root:

```bash
git init
git add .
git status          # make sure .env and caches are NOT staged
git commit -m "Build Routset: voice-first all-India mandi advisor"
git branch -M main
git remote add origin https://github.com/<your-username>/routset.git
git push -u origin main
```

If you use the GitHub CLI, you can create the repo and push in one step after committing:

```bash
gh repo create routset --public --source=. --remote=origin --push
```

`.env` is gitignored — never commit your data.gov.in API key. `.dockerignore` also keeps `.env`, caches, `node_modules`, the presentation deck and local docs out of the Docker build context.

### 2. Deploy with Render Blueprint

1. Sign in at [render.com](https://render.com) and choose **New + → Blueprint**.
2. Connect your GitHub repository.
3. Render reads `render.yaml` and proposes the `routset` free Docker web service.
4. When prompted for `DATA_GOV_API_KEY`, paste your data.gov.in key (it is marked `sync: false`, so it is never read from the repo).
5. Apply the Blueprint and wait for the deploy. Render checks `/api/health` and gives you a public `https://<service>.onrender.com` URL.

### Manual Render setup (alternative)

If you prefer not to use the Blueprint:

1. **New + → Web Service** → connect the repository.
2. Language: **Docker**; Dockerfile path: `./Dockerfile`.
3. Health check path: `/api/health`.
4. Plan: **Free**.
5. Add environment variable `DATA_GOV_API_KEY` with your data.gov.in key.
6. Deploy.

Render injects `PORT`; the container script binds to it automatically. `espeak-ng` is installed inside the image, so spoken answers work on Render without extra system packages. The free instance spins down after inactivity (the next visit cold-starts it), and `backend/.cache/` is ephemeral across restarts/deploys. Pushes to the connected branch redeploy automatically.

## How it works

```
Farmer speaks / types
        │
        ▼
POST /api/parse  ──►  crop + quantity (quintals) + village/town/state (English / Hindi / Marathi)
        │
        ▼
Confirm or edit details + transport rate
        │
        ▼
POST /api/advise
        │
        ├─ resolve the place: 44 curated Maharashtra towns first, then the
        │  all-India market directory, then Nominatim (live mode)
        ├─ road distance ≈ haversine × 1.28  (travel time = distance / 38 km/h)
        ├─ spoilage % = crop base + per-hour rate × travel time (capped)
        ├─ transport = distance × transport rate × quantity
        ├─ mandi charges = commission % on sale value + flat fee/quintal
        └─ rank by take-home = price × (1 − spoilage) × quantity − transport − charges
        │
        ▼
Top 3 mandi cards + all-mandi table + insight + spoken answer
```

### Formula

```
take_home = price × (1 − spoilage) × quantity − transport − mandi charges
```

### Default assumptions

- **Prices**: live daily Agmarknet modal prices across India when `DATA_GOV_API_KEY` is configured; otherwise a 15-mandi Maharashtra demo snapshot dated **14 Dec 2026**, clearly labelled as demo data in the UI. Live prices use the median modal price when a mandi reports multiple varieties/grades, show the reported min–max range, and only include mandis that reported on the latest date for that crop. In live mode, Routset compares mandis within about 350 km (or the nearest 15 if fewer than 5 are in range).
- **Transport rate**: ₹1.5 per quintal per km (editable in the form).
- **Road distance**: straight-line haversine × 1.28; average speed 38 km/h.
- **Spoilage**: tomato 3% + 0.8%/hr (cap 14%), onion 2% + 0.35%/hr (cap 9%), potato 1.5% + 0.25%/hr (cap 7%).
- **Mandi charges**: curated mandis use commission 1.0–1.5% + flat ₹20–30/quintal; other live mandis use 1.2% commission + ₹20/quintal.
- **Place resolution**: curated Maharashtra villages first, then the bundled all-India directory (districts, states and ~2,900 markets), then OpenStreetMap Nominatim for other places. Online geocodes are cached locally in `backend/.cache/geocodes.json`.

These are estimates for a decision aid, not a price guarantee.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Liveness check |
| `GET` | `/api/meta` | Crops, languages, villages, mandis, defaults, price date, live coverage |
| `POST` | `/api/parse` | Extract crop, quantity, village from free text |
| `POST` | `/api/advise` | Rank mandis by take-home for a request |
| `POST` | `/api/speech` | Synthesize spoken answer or mandi card as WAV audio |
| `POST` | `/api/prices/refresh` | Force-refresh the live Agmarknet snapshot (requires `DATA_GOV_API_KEY`) |

Example:

```bash
curl -s http://localhost:8000/api/advise \
  -H 'Content-Type: application/json' \
  -d '{"crop":"tomato","quantity_quintals":2,"village":"Shirur","transport_rate":1.5,"language":"en"}'
```

`/docs` exposes interactive Swagger UI.

## Project structure

```
Routset/
├── README.md
├── Dockerfile
├── render.yaml
├── .dockerignore
├── start.sh
├── Routset ADAPTIX 2026 Round 1.pptx
├── docs/
│   └── screenshots/        # README screenshots
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              # FastAPI routes, static frontend serving
│   │   ├── data.py              # Demo mandis, demo prices, villages, crops
│   │   ├── prices.py            # Live all-India Agmarknet provider + cache + fallback
│   │   ├── speech.py            # Server-side WAV speech synthesis (espeak-ng) + cache
│   │   ├── places.py            # All-India directory lookup + centroids + Nominatim
│   │   ├── mandi_directory.csv  # Market coordinate seed data with source labels
│   │   ├── parser.py            # Trilingual text extraction
│   │   ├── advisor.py           # Distance, spoilage, charges and take-home ranking
│   │   └── schemas.py           # Request models
│   └── tests/                   # API, places, prices and speech tests
└── frontend/
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── styles.css
        ├── components/   # Header, CapturePanel, Results, EmptyState, Assumptions
        └── lib/          # API client, speech hook, i18n strings, formatting
```

## Using live Agmarknet / data.gov.in prices

Live prices are implemented in `backend/app/prices.py`:

1. It queries the data.gov.in Agmarknet resource `9ef84268-d588-465a-a308-a864a43d0070` for all-India tomato, onion and potato records, with pagination.
2. Curated Maharashtra mandis keep their stable IDs via `MARKET_ALIASES`; other live markets become snapshot mandis with dynamic IDs and coordinates from `mandi_directory.csv` (exact market, district centroid or state centroid fallback).
3. Each mandi/crop gets a snapshot from the latest arrival date: median modal price across varieties/grades, plus the reported min–max price range.
4. The snapshot (schema v2, `scope: "india"`) is cached for 3 hours and exposed to the advisor; `advisor.py` resolves places and ranks from snapshot mandis. If all three crops cannot be fetched, the app keeps the last cache or falls back to the demo snapshot.
5. The UI shows **Live Agmarknet** vs **Demo snapshot**, the price date, and a live-data disclaimer.

The market coordinate seed `backend/app/mandi_directory.csv` is derived from India Data Portal agriculture-marketing datasets (CKAN resources `078fd1ea-dab6-4aca-aed9-3a4b8b2c761d` and `21ecb9f0-7bf9-42d0-af24-df2e230e4a0a`), supplemented by OpenStreetMap Nominatim lookups; the `source` column records provenance. OpenStreetMap data is © OpenStreetMap contributors. Remaining production upgrades: real routing (OSRM/OpenRouteService) and a commercial geocoder/SLA for very high traffic.

## Known limits and next steps

- Voice **input** uses the browser Web Speech API and works best in Chrome/Edge; the typed one-line input and full form work everywhere. For wider device support, swap in Bhashini or Whisper on the server.
- Speech **output** uses server-side `espeak-ng` voices in `en`, `hi` and `mr`; these are synthetic. If server audio is unavailable, the browser's installed voices are used as fallback, so exact Hindi/Marathi voice quality varies by device.
- The curated village list covers 44 Maharashtra towns/villages for demo/offline use. In live mode, other Indian villages, towns, districts and states resolve through the market directory and Nominatim; localities missing from both return suggestions instead of guessing a distance.
- Live mode depends on a data.gov.in API key and Agmarknet reporting; a mandi with no arrival on the latest date is omitted from rankings. Without a key the app shows demo data, clearly labelled. Even in live mode, confirm arrivals and quality at the mandi before selling.
- Future: truck pooling, short-term price trend forecasts, WhatsApp/IVR access, more crops/languages, FPO dashboards.

## Hackathon submission

Round 1 deck: `Routset ADAPTIX 2026 Round 1.pptx` (solo participant: Sahil Khwaja Qureshi).
