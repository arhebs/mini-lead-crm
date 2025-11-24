#!/usr/bin/env bash
set -euo pipefail

# Config
IMAGE="minicrm"
HOST="localhost"
PORT="8001"
BASE="http://${HOST}:${PORT}"

# Colors for clarity
green() { printf "\033[32m%s\033[0m\n" "$*"; }
yellow() { printf "\033[33m%s\033[0m\n" "$*"; }

cleanup() {
  docker rm -f minicrm-qa >/dev/null 2>&1 || true
}
trap cleanup EXIT

green "1) Start container on ${PORT}"
cleanup
docker run --name minicrm-qa -p ${PORT}:8000 -d "${IMAGE}"
sleep 3

green "2) Create operators"
http --check-status POST ${BASE}/admin/operators name=Alice active:=true load_limit:=2
http --check-status POST ${BASE}/admin/operators name=Bob   active:=true load_limit:=1

green "3) Create source"
SRC_ID=$(http --check-status POST ${BASE}/admin/sources name=Website | jq -r '.id')
echo "Source id: ${SRC_ID}"

green "4) Configure weights"
http --check-status POST ${BASE}/admin/config source_id:=${SRC_ID} operator_id:=1 weight:=70
http --check-status POST ${BASE}/admin/config source_id:=${SRC_ID} operator_id:=2 weight:=30

green "5) Register four leads (expect last to be unassigned due to capacity)"
for n in 1 2 3 4; do
  http --check-status POST ${BASE}/leads/register external_id=lead-${n} source_id:=${SRC_ID} extra_data:="{\"plan\":\"p${n}\"}"
done

green "6) List leads"
http --check-status GET ${BASE}/leads

green "7) Close one interaction (pick first open from list)"
INT_ID=$(http GET ${BASE}/leads | jq -r '.[] | .interactions[] | select(.status=="open") | .id' | head -n1)
echo "Closing interaction ${INT_ID}"
http --check-status PATCH ${BASE}/leads/interactions/${INT_ID} status=closed

green "8) Register one more lead (should assign to Alice now that she has capacity)"
http --check-status POST ${BASE}/leads/register external_id=lead-5 source_id:=${SRC_ID}

green "9) Stats"
http --check-status GET ${BASE}/stats

green "10) Validation checks"
yellow " - weight=0 should fail"
http --ignore-stdin --print=hHB --check-status POST ${BASE}/admin/config source_id:=${SRC_ID} operator_id:=1 weight:=0 || true
yellow " - bad interaction id 404"
http --ignore-stdin --print=hHB --check-status PATCH ${BASE}/leads/interactions/9999 status=closed || true
yellow " - bad source_id FK"
http --ignore-stdin --print=hHB --check-status POST ${BASE}/leads/register external_id=bad-source source_id:=999 || true

green "Done. Stop container."
cleanup
