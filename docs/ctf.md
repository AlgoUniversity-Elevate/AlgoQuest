# CTF Arena

The arena's UI lives here (`/ctf`, `frontend/app/routes/ctf*.tsx`, `components/ctf/`). Its backend is a **separate service** with its own database: events, challenges, flags and scoreboards are all managed there.

## How they connect
1. The frontend calls `POST /api/ctf-token` on this backend (`backend/config/ctf_token.py`) and gets a 5 minute token carrying the user id, display name, staff flag and enrolled cohort slugs.
2. It calls `/api/ctf/...` on the CTF service with that token.

## What the UI shows
* Per-team instances (`InstancePanel`), writeups (`Writeups`) inside the challenge dialog.
* A progress and badge card on the dashboard and profile (`CtfProgressCard`), hidden if the service is unreachable.
* The scoreboard refreshes every 5 seconds.

## Local development
Start the CTF service on port 8001 (see its README), then run this app as usual. `backend/.env` and `frontend/.env` need the `CTF_*` entries from the `.env.example` files.

## Production
* Set the same `CTF_JWT_SECRET` (32+ random characters) on both backends.
* `deploy/nginx.conf` routes `/api/ctf/`, `/ctf-admin/` and `/ctf-static/` to the service on port 8001. Leave `VITE_CTF_API_URL` unset.

Events and challenges are managed at `/ctf-admin/`. Data in the old `ctf_*` tables of this database is not used or migrated.
