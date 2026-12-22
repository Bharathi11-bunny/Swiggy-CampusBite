# Swiggy 3.0 — CampusBite

A full-stack campus food discovery prototype with four connected modules:

1. **CampusBite** — restaurant discovery, menus, student profile, cart and prototype orders.
2. **GroupFeast** — create/join groups, shared cart, coupon and simulated payment APIs.
3. **Hostel Hours** — hostel directory and saved restaurant availability alerts.
4. **Food Intelligence** — AI chat and personalized food recommendations (Gemini optional; local fallback available).

## Project structure

```text
swiggy 3.0/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   ├── services/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── schemas.py
│   │   └── seed.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Requirements

- Python 3.10 or newer (Python 3.12 recommended)
- Node.js 20 or newer and npm
- VS Code

## Run in VS Code (Windows PowerShell)

Open the extracted **swiggy 3.0** folder in VS Code. Start two terminals.

### Terminal 1 — Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If Python 3.12 is not installed, use `python -m venv .venv` instead of `py -3.12 -m venv .venv`.

Backend API: http://127.0.0.1:8000  
Swagger API docs: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/health

### Terminal 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (normally http://localhost:5173).

## Optional Gemini AI setup

Open `backend/.env` and set your own Google Gemini API key:

```env
GEMINI_API_KEY=your_actual_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Restart the backend after changing `.env`. The app can also run without a Gemini key using its local fallback assistant.

## Swiggy MCP integration

The backend contains an adapter for the documented Swiggy Food MCP interface. By default, the project uses local SQLite sample data. Live Swiggy MCP access requires authorized Swiggy Builders Club OAuth 2.1 credentials and access. Do not put access tokens in frontend code. Do not enable live mode unless you have valid authorization and credentials.

## Important prototype limitations

- Orders are saved to the local SQLite database as **simulated prototype orders**. They are not submitted to Swiggy.
- Payment is simulated; no real payment is collected.
- Hostel alerts are saved in the database. Push notifications and SMS delivery are not configured.
- Restaurant/menu seed data is sample data unless an authorized live Swiggy MCP connection is configured.
- Gemini live answers require your own API key. The local fallback works without it.

## Troubleshooting

- **Frontend says backend is unavailable:** start the backend first and check http://127.0.0.1:8000/health.
- **`uvicorn` is not recognized:** activate the virtual environment and run `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
- **PowerShell blocks activation:** run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. Alternatively run `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe -m uvicorn ...` without activation.
- **Port 8000 or 5173 is busy:** stop the other process or use another port; update `VITE_API_URL` in `frontend/.env` if you change the backend port.


## Phone login (local demo)
The app now opens with a phone-number login/sign-up screen. For local testing, request an OTP and use **123456**. This is a development-only OTP flow: it does not send SMS. Before deployment, connect an SMS OTP provider and replace the fixed demo OTP implementation in `backend/app/main.py`. The app stores login sessions in SQLite and requires a bearer token for its API routes. Use the logout icon at the bottom of the left sidebar to sign out.
