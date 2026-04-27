"""
오픈클로(OpenClaw)에서 실행하는 신호 전송 스크립트
오픈클로의 Skill로 등록해두면 자동 실행됩니다.

오픈클로 설정 예시:
  매일 장 시작 9:00에 시장 분석 후 이 스크립트 실행
  분석 결과를 JSON으로 만들어 라즈베리파이 서버로 전송
"""

import hmac
import hashlib
import httpx
import json
import uuid
import os

# ─── 설정 (오픈클로의 환경변수 or 설정파일에서 읽기) ────────────
SERVER_URL     = os.getenv("TRADING_SERVER_URL", "http://라즈베리파이IP:8000")
SIGNAL_SECRET  = os.getenv("SIGNAL_SECRET_KEY", "여기에_시크릿키")

def make_signature(body: str) -> str:
    """HMAC-SHA256 서명 생성"""
    return hmac.new(
        SIGNAL_SECRET.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()

def send_signal(
    stock_code:   str,
    stock_name:   str,
    action:       str,   # "BUY" | "SELL" | "HOLD"
    confidence:   float, # 0.0 ~ 1.0
    reason:       str,
    quantity:     int | None = None,
    target_price: int | None = None,
) -> dict:
    """
    오픈클로가 분석 완료 후 이 함수를 호출합니다.
    실제 매매 여부는 서버(라즈베리파이)에서 결정합니다.
    """
    payload = {
        "signal_id":    str(uuid.uuid4()),
        "stock_code":   stock_code,
        "stock_name":   stock_name,
        "action":       action,
        "confidence":   confidence,
        "reason":       reason,
        "quantity":     quantity,
        "target_price": target_price,
    }
    body = json.dumps(payload, ensure_ascii=False)
    signature = make_signature(body)

    try:
        resp = httpx.post(
            f"{SERVER_URL}/signal/receive",
            content=body,
            headers={
                "Content-Type":       "application/json",
                "X-Signal-Signature": signature,
            },
            timeout=10,
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


# ─── 사용 예시 ──────────────────────────────────────────────────
if __name__ == "__main__":
    # 오픈클로가 분석한 결과를 여기에 채워서 보냄
    result = send_signal(
        stock_code  = "005930",
        stock_name  = "삼성전자",
        action      = "BUY",
        confidence  = 0.78,
        reason      = "RSI 30 이하 과매도 구간, 거래량 급증, 120일선 지지 확인",
        quantity    = 10,
        target_price= 75000,
    )
    print("서버 응답:", result)
