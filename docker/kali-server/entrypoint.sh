#!/usr/bin/env bash
set -euo pipefail

export PATH="/opt/mcp-kali-venv/bin:${PATH}"
export SAFE_LAB="${SAFE_LAB:-true}"
export API_PORT="${API_PORT:-5000}"

cd /opt/mcp-kali-server/kali-server

exec python kali_server.py --port "${API_PORT}"
