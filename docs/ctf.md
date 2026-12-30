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
* nginx routes `/api/ctf/`, `/ctf-admin/` and `/ctf-static/` to the service on port 8001 through
  `deploy/nginx-ctf-routes.conf`, installed as `/etc/nginx/snippets/ctf-routes.conf` (`deploy.sh` keeps it
  in sync). Leave `VITE_CTF_API_URL` unset. To restrict `/ctf-admin/` to your IPs, add
  `/etc/nginx/snippets/ctf-admin-allow.conf` with `allow <ip>;` lines and a final `deny all;`.
* This backend contains no CTF models or API. A CTF token is only a sign-in for the CTF service and is
  rejected everywhere else.
* Deploying the service: `deploy/gunicorn-ctf.service` and `deploy/deploy-ctf.sh`.

Events and challenges are managed at `/ctf-admin/`. Data in any old `ctf_*` tables of this database is not
used or migrated.

## Arpanet SSH wargame (Script Kiddie tier)
Arpanet is a 34 level Linux and SSH wargame run as one Docker container (`arpanet/` in the CTF repository).
Players `ssh arpanetN@<host> -p 2220`; the password a level hands out is the flag they submit here for the
previous level, so a level only scores once the player really got into the next one.

1. Choose a secret (32+ chars) and keep it in `ctf-backend/.env` as `ARPANET_SECRET`, with `ARPANET_HOST`
   set to the public name players connect to.
2. Build and start the container with the same secret: `ARPANET_SECRET=... ./up.sh` in `arpanet/`.
3. Score the levels: `python manage.py import_arpanet` in the CTF backend (`deploy-ctf.sh` runs it when
   `ARPANET_SECRET` is set). The Script Kiddie tier shows "Soon" until this has run.
4. Open inbound `2220` and `30000-32000` (TCP) on the host firewall and cloud network group.

If the secret changes, rebuild the container and re-run `import_arpanet`.

Production notes: the players share one container, so give it memory and process limits, block its
outbound connections (including the cloud metadata address) and keep `ARPANET_SECRET` out of git. The
passwords are shared flags, so this tier is for practice, not ranked scoring.
