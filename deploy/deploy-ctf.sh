

set -euo pipefail

CTF_DIR="${CTF_DIR:-$HOME/ctf-backend}"
BACKEND_DIR="$CTF_DIR/backend"
IMPORT_CHALLENGES=true
[ "${1:-}" = "--skip-challenges" ] && IMPORT_CHALLENGES=false

log() { echo "[$(date '+%H:%M:%S')] $1"; }

[ -f "$CTF_DIR/.env" ] || { echo "Missing $CTF_DIR/.env (see deploy/README.md)"; exit 1; }

cd "$CTF_DIR"
if [ -d .git ]; then
    log "Pulling latest CTF code..."
    git fetch origin
    git reset --hard origin/main
else
    log "No git checkout in $CTF_DIR: using the files already there (rsync them first)"
fi

cd "$BACKEND_DIR"
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
log "Installing dependencies..."
pip install -q -r requirements.txt

# Load the service environment for manage.py
set -a; source "$CTF_DIR/.env"; set +a

log "Running migrations..."
python manage.py migrate --noinput
log "Collecting static files..."
python manage.py collectstatic --noinput
if [ "$IMPORT_CHALLENGES" = true ]; then
    log "Importing challenges..."
    python manage.py import_challenges ../challenges
fi
# Arpanet SSH wargame: scores its levels when its secret is configured
if [ -n "${ARPANET_SECRET:-}" ]; then
    log "Importing Arpanet levels..."
    python manage.py import_arpanet
fi
python manage.py check --deploy --fail-level ERROR
deactivate

log "Restarting gunicorn-ctf..."
sudo systemctl restart gunicorn-ctf
sleep 3

if ! sudo systemctl is-active --quiet gunicorn-ctf; then
    echo "gunicorn-ctf failed to start! Check: sudo journalctl -u gunicorn-ctf -n 50"; exit 1
fi
CODE=$(curl -s -o /dev/null -w '%{http_code}' -H "Host: ${CTF_HEALTH_HOST:-localhost}" http://127.0.0.1:8001/api/ctf/events)
[ "$CODE" = "200" ] && log "Health check OK (/api/ctf/events -> 200)" \
    || { echo "Health check failed (HTTP $CODE). Is the Host in ALLOWED_HOSTS? Set CTF_HEALTH_HOST."; exit 1; }
log "CTF deployment complete"
