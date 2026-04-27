#!/usr/bin/env bash
# 삼성전자 현재가 주문 스크립트
# 사용법: sh send_samsung.sh [BUY|SELL] [수량] [이유]
set -eu

SECRET="${SIGNAL_SECRET_KEY:-$(grep SIGNAL_SECRET_KEY "$(dirname "$0")/.env" | cut -d= -f2)}"
HOST="${SIGNAL_HOST:-http://localhost:8000}"

ACTION="${1:-BUY}"
QUANTITY="${2:-1}"
REASON="${3:-삼성전자 현재가 주문}"

BODY=$(printf '{"signal_id":"%s","stock_code":"005930","stock_name":"삼성전자","action":"%s","confidence":0.9,"reason":"%s","quantity":%s}' \
  "$(uuidgen)" "$ACTION" "$REASON" "$QUANTITY")

SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $2}')

echo "▶ 삼성전자 ${ACTION} ${QUANTITY}주 (현재가 자동 조회)"
echo ""

curl -s -X POST "$HOST/signal/receive" \
  -H "Content-Type: application/json" \
  -H "x-signal-signature: $SIG" \
  -d "$BODY" | python3 -m json.tool
