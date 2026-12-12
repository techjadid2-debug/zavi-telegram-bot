#!/usr/bin/env bash
# First installation only; never overwrites an existing service or checkout.
set -Eeuo pipefail
umask 022

readonly APP=/opt/zavi-agro
readonly UNIT=/etc/systemd/system/zavi-agro.service
readonly REV=bc008615e431b9a5b04de0ba96a501e926c204f9
readonly ORIGIN=https://github.com/techjadid2-debug/zavi-telegram-bot.git
readonly HEALTH=http://127.0.0.1:8084/health
readonly SCENES='http://127.0.0.1:8084/api/scenes?bbox=72.04,40.51,72.08,40.55&start=2026-11-12&end=2026-12-12'
die() { printf 'Zavi: %s\n' "$*" >&2; exit 1; }
[[ ${EUID} -eq 0 ]] || die "Use sudo on the authorized Ubuntu server."
for bin in git python3 curl ss systemctl flock; do
    command -v "$bin" >/dev/null || die "Missing command: $bin"
done
python3 -c 'import sys; assert sys.version_info >= (3, 10)' || die "Python 3.10+ required."
[[ -x /usr/bin/python3 ]] || die "/usr/bin/python3 missing."
[[ -d /run/systemd/system ]] || die "systemd is not running."
exec 9>/run/lock/zavi-agro.install.lock
flock -n 9 || die "Another Zavi installation is running."
if [[ -e "$APP" || -L "$APP" || -e "$UNIT" || -L "$UNIT" ]] || systemctl cat zavi-agro.service >/dev/null 2>&1; then
    die "Zavi path or service already exists; no changes made."
fi
listeners=$(ss -H -ltn 'sport = :8084') || die "Cannot inspect port 8084."
[[ -z "$listeners" ]] || die "Port 8084 is in use; no changes made."

stage=$(mktemp -d /opt/.zavi-agro-install.XXXXXX)
owned_app=0
owned_unit=0
finished=0
cleanup() {
    local code=$?
    set +e
    if [[ $finished -eq 0 ]]; then
        if [[ $owned_unit -eq 1 ]]; then
            systemctl disable --now zavi-agro.service >/dev/null 2>&1
            rm -f -- "$UNIT"
            systemctl daemon-reload >/dev/null 2>&1
        fi
        if [[ $owned_app -eq 1 ]]; then
            rm -rf -- "$APP"
        fi
    fi
    rm -rf -- "$stage"
    return "$code"
}
trap cleanup EXIT
git clone --quiet --branch zavi-agro-mvp --single-branch -- "$ORIGIN" "$stage/app"
git -C "$stage/app" checkout --quiet --detach "$REV"
[[ "$(git -C "$stage/app" rev-parse HEAD)" == "$REV" ]] || die "Unexpected checkout revision."
(cd "$stage/app/agrar"; PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -m unittest -q test_serve test_zavi_stac)
mv -T --no-clobber -- "$stage/app" "$APP"
[[ ! -e "$stage/app" ]] || die "Zavi checkout appeared during installation; no overwrite."
owned_app=1
# noclobber prevents overwriting a unit that appeared during preflight.
(set -o noclobber; cat "$APP/agrar/zavi-agro.service" > "$UNIT")
owned_unit=1
systemctl daemon-reload
systemctl start zavi-agro.service
healthy=0
for attempt in {1..15}; do
    if curl --silent --fail --max-time 2 "$HEALTH" > "$stage/health.json"; then
        healthy=1; break
    fi
    sleep 1
done
[[ $healthy -eq 1 ]] || die "Zavi health check timed out."
/usr/bin/python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); assert p=={"status":"ok","service":"zavi-agro"}' "$stage/health.json"
curl --silent --show-error --fail --max-time 45 "$SCENES" > "$stage/scenes.json"
/usr/bin/python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); assert p["scenes"] and p["area"]=="quva_demo_not_a_field"; print("Quva:",len(p["scenes"]),"Sentinel-2 scenes")' "$stage/scenes.json"
systemctl enable zavi-agro.service
systemctl is-active --quiet zavi-agro.service
finished=1
printf 'Zavi installed at %s and running at http://127.0.0.1:8084\n' "$REV"
