# SkillBridge AI Frontend

React + Vite frontend for the SkillBridge AI Flask backend.

## Development

```bash
npm install
npm run dev
```

The Vite development server runs at `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:5000`.

To connect to a different Flask host, set `VITE_API_URL` in `.env`.

## Production

```bash
npm run build
npm run preview
```
