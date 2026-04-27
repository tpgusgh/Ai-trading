"""
모의투자 테스트 스크립트
로컬에서 테스트 신호를 서버로 전송합니다.
"""

import httpx
import json
import uuid
import hmac
import hashlib
import os
from dotenv import load_dotenv

load_dotenv()

SERVER_URL = os.getenv("TRADING_SERVER_URL", "http://localhost:8000")
SIGNAL_SECRET = os.getenv("SIGNAL_SECRET_KEY", "changeme")
ALLOWED_IPS = os.getenv("ALLOWED_IPS", "127.0.0.1")


def make_signature(body: str) -> str:
    """HMAC-SHA256 서명 생성"""
    return hmac.new(
        SIGNAL_SECRET.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()


def test_send_signal(
    stock_code: str,
    stock_name: str,
    action: str,
    confidence: float,
    reason: str,
    quantity: int = 10,
    target_price: int = None,
) -> dict:
    """테스트 신호 전송"""
    
    payload = {
        "signal_id": str(uuid.uuid4()),
        "stock_code": stock_code,
        "stock_name": stock_name,
        "action": action,
        "confidence": confidence,
        "reason": reason,
        "quantity": quantity,
        "target_price": target_price,
    }
    
    body = json.dumps(payload, ensure_ascii=False)
    signature = make_signature(body)
    
    try:
        resp = httpx.post(
            f"{SERVER_URL}/signal/receive",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Signal-Signature": signature,
            },
            timeout=10,
        )
        result = resp.json()
        print(f"\n{'='*60}")
        print(f"[{action}] {stock_name} ({stock_code})")
        print(f"신뢰도: {confidence:.0%} | 수량: {quantity}주")
        print(f"상태코드: {resp.status_code}")
        print(f"응답: {result.get('message', result)}")
        print(f"{'='*60}")
        return result
    except Exception as e:
        print(f"❌ 오류: {e}")
        return {"error": str(e)}


def check_account_status():
    """계좌 상태 확인"""
    try:
        resp = httpx.get(f"{SERVER_URL}/dashboard/account", timeout=10)
        account = resp.json()
        
        print(f"\n{'='*60}")
        print("📊 모의투자 계좌 상태")
        print(f"{'='*60}")
        print(f"모드: {account['mode']}")
        print(f"잔액: {account['balance']:,}원")
        print(f"보유자산: {account['holdings_value']:,}원")
        print(f"총자산: {account['total_assets']:,}원")
        print(f"손익: {account['total_profit']:+,}원 ({account['profit_rate']:+.2f}%)")
        
        if account['positions']:
            print(f"\n보유 종목:")
            for pos in account['positions']:
                print(f"  {pos['stock_code']}: {pos['quantity']:,}주 @ 평단 {pos['avg_price']:,}원")
        else:
            print(f"\n보유 종목: 없음")
        
        print(f"{'='*60}\n")
        return account
    except Exception as e:
        print(f"❌ 계좌 조회 오류: {e}")
        return None


def check_trade_history(limit: int = 5):
    """최근 거래 기록 확인"""
    try:
        resp = httpx.get(f"{SERVER_URL}/dashboard/trades?limit={limit}", timeout=10)
        trades = resp.json()
        
        print(f"\n{'='*60}")
        print(f"📈 최근 {limit}건 거래 기록")
        print(f"{'='*60}")
        
        if not trades:
            print("거래 기록이 없습니다.")
        else:
            for t in trades:
                print(f"\n[{t['action']}] {t['stock_name']} ({t['stock_code']})")
                print(f"  수량: {t['quantity']:,}주 @ {t['price']:,}원 = {t['amount']:,}원")
                print(f"  상태: {t['status']} | 시간: {t['created_at']}")
                if t['profit'] != 0:
                    print(f"  손익: {t['profit']:+,}원")
        
        print(f"{'='*60}\n")
        return trades
    except Exception as e:
        print(f"❌ 거래 기록 조회 오류: {e}")
        return None


if __name__ == "__main__":
    print("\n🚀 모의투자 시스템 테스트 시작\n")
    
    # 1단계: 계좌 상태 확인 (초기)
    check_account_status()
    
    # 2단계: 매수 신호 1 - 삼성전자
    print("1️⃣  매수 신호 전송: 삼성전자")
    test_send_signal(
        stock_code="005930",
        stock_name="삼성전자",
        action="BUY",
        confidence=0.85,
        reason="RSI 30 이하 과매도 + 거래량 급증",
        quantity=10,
        target_price=75000,
    )
    
    # 3단계: 계좌 상태 확인 (매수 후)
    check_account_status()
    check_trade_history(limit=5)
    
    # 4단계: 매수 신호 2 - SK하이닉스
    print("2️⃣  매수 신호 전송: SK하이닉스")
    test_send_signal(
        stock_code="000660",
        stock_name="SK하이닉스",
        action="BUY",
        confidence=0.72,
        reason="이동평균선 정배열 + 양봉 확인",
        quantity=5,
        target_price=85000,
    )
    
    # 5단계: 계좌 상태 확인 (2번 매수 후)
    check_account_status()
    check_trade_history(limit=10)
    
    # 6단계: 매도 신호 - 삼성전자 (일부 수익 실현)
    print("3️⃣  매도 신호 전송: 삼성전자 5주")
    test_send_signal(
        stock_code="005930",
        stock_name="삼성전자",
        action="SELL",
        confidence=0.90,
        reason="목표가 도달 + 추격 매수 신호 약화",
        quantity=5,
        target_price=None,
    )
    
    # 7단계: 최종 계좌 상태
    print("4️⃣  최종 계좌 상태")
    final_account = check_account_status()
    check_trade_history(limit=10)
    
    print("\n✅ 테스트 완료!\n")
