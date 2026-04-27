"""
trade.py — 호가 확인 → 수량 계산 → 지정가 주문을 한 번에 처리
사용법:
  python3 trade.py --code 078930 --name GS --action BUY --confidence 0.85 --reason "분석 근거"
  python3 trade.py --code 078930 --name GS --action SELL --confidence 0.80 --reason "분석 근거"
"""

import argparse, hmac, hashlib, httpx, json, uuid, os, sys
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

SERVER_URL    = os.getenv("TRADING_SERVER_URL", "https://api.mieung.kr")
SIGNAL_SECRET = os.getenv("SIGNAL_SECRET_KEY", "")
API_KEY       = SIGNAL_SECRET

if not SIGNAL_SECRET:
    sys.exit("❌ .env에 SIGNAL_SECRET_KEY가 없습니다.")

HEADERS = {"X-Api-Key": API_KEY, "Content-Type": "application/json"}


def api_get(path):
    resp = httpx.get(f"{SERVER_URL}{path}", headers=HEADERS, timeout=10)
    resp.raise_for_status()
    return resp.json()


def make_signature(body: str) -> str:
    return hmac.new(SIGNAL_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()


def send_signal(code, name, action, confidence, reason, quantity, price):
    payload = {
        "signal_id":  str(uuid.uuid4()),
        "stock_code": code,
        "stock_name": name,
        "action":     action.upper(),
        "confidence": float(confidence),
        "reason":     reason,
        "order_type": "LIMIT",
        "quantity":   int(quantity),
        "target_price": int(price),
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    sig  = make_signature(body)
    resp = httpx.post(
        f"{SERVER_URL}/signal/receive",
        content=body,
        headers={"Content-Type": "application/json", "x-signal-signature": sig},
        timeout=10,
    )
    return resp.json()


def main():
    parser = argparse.ArgumentParser(description="호가 확인 후 지정가 주문")
    parser.add_argument("--code",       required=True,             help="종목코드")
    parser.add_argument("--name",       required=True,             help="종목명")
    parser.add_argument("--action",     required=True,             help="BUY / SELL")
    parser.add_argument("--confidence", required=True, type=float, help="신뢰도 0.0~1.0")
    parser.add_argument("--reason",     required=True,             help="매매 근거")
    args = parser.parse_args()

    if args.confidence < 0.7:
        sys.exit(f"❌ 신뢰도 {args.confidence} < 0.7 → HOLD")

    # 1. 예수금 조회
    account = api_get("/kiwoom/account")
    cash    = int(account.get("cash", 0))
    print(f"💰 예수금: {cash:,}원")

    # 2. 호가 조회
    quote      = api_get(f"/kiwoom/quote/{args.code}")
    sell_price = int(quote.get("sel_fpr_bid", 0))  # 매도1호가 = BUY 체결가
    buy_price  = int(quote.get("buy_fpr_bid", 0))  # 매수1호가 = SELL 체결가
    print(f"📊 {args.name}({args.code}) 매도1호가: {sell_price:,}원 | 매수1호가: {buy_price:,}원")

    if args.action.upper() == "BUY":
        if sell_price <= 0:
            sys.exit("❌ 호가 0 → 장외시간, 주문 취소")
        if sell_price > cash:
            sys.exit(f"❌ 1주 가격({sell_price:,}원) > 예수금({cash:,}원) → 주문 취소")
        qty   = max(1, int(cash * 0.90 / sell_price))
        price = sell_price
        print(f"📌 BUY 지정가: {price:,}원 × {qty}주 = {price*qty:,}원")

    else:  # SELL
        if buy_price <= 0:
            sys.exit("❌ 호가 0 → 장외시간, 주문 취소")
        holdings = {h["stock_code"]: h["quantity"] for h in account.get("holdings", [])}
        qty = holdings.get(args.code, 0)
        if qty <= 0:
            sys.exit(f"❌ {args.name} 보유수량 없음 → 주문 취소")
        price = buy_price
        print(f"📌 SELL 지정가: {price:,}원 × {qty}주")

    # 3. 주문 전송
    result = send_signal(args.code, args.name, args.action, args.confidence, args.reason, qty, price)
    status = "✅ 접수" if result.get("accepted") else "⚠️  거절"
    print(f"{status} | {result.get('message', result)}")


if __name__ == "__main__":
    main()
