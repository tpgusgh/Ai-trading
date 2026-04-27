#!/usr/bin/env bash
# 매매 신호 전송 스크립트 - 서명 자동 계산
set -eu

SECRET="${SIGNAL_SECRET_KEY:-$(grep SIGNAL_SECRET_KEY "$(dirname "$0")/.env" | cut -d= -f2)}"
HOST="${SIGNAL_HOST:-http://localhost:8000}"

STOCK_CODE="${1:-005930}"
STOCK_NAME="${2:-삼성전자}"
ACTION="${3:-BUY}"
CONFIDENCE="${4:-0.85}"
REASON="${5:-매수 신호}"
QUANTITY="${6:-2}"

BODY=$(printf '{"signal_id":"%s","stock_code":"%s","stock_name":"%s","action":"%s","confidence":%s,"reason":"%s","quantity":%s}' \
  "$(uuidgen)" "$STOCK_CODE" "$STOCK_NAME" "$ACTION" "$CONFIDENCE" "$REASON" "$QUANTITY")

SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $2}')

echo "▶ 전송 내용: $BODY"
echo "▶ 서명: $SIG"
echo ""

curl -s -X POST "$HOST/signal/receive" \
  -H "Content-Type: application/json" \
  -H "x-signal-signature: $SIG" \
  -d "$BODY" | python3 -m json.tool
