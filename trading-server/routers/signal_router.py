import uuid, os, hmac, hashlib
from fastapi import APIRouter, HTTPException, Header, Depends, Request
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db, SignalRecord
from ip_whitelist import require_allowed_ip
from auth import require_session
from dotenv import load_dotenv
from models import TradingSignal
import kiwoom_bridge

load_dotenv()

load_dotenv()

SIGNAL_SECRET = os.getenv("SIGNAL_SECRET_KEY", "changeme")

router = APIRouter(prefix="/signal", tags=["매매신호"])

class SignalResponse(BaseModel):
    accepted:  bool
    signal_id: str
    message:   str

def verify_signal_signature(body: str, signature: str) -> bool:
    expected = hmac.new(SIGNAL_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode('utf-8'), signature.encode('utf-8'))

def risk_check(signal: TradingSignal) -> tuple[bool, str]:
    if signal.confidence < 0.6:
        return False, f"신뢰도 부족: {signal.confidence:.0%} (최소 60% 필요)"
    if signal.action == "HOLD":
        return False, "HOLD 신호 - 주문 없음"
    if not signal.stock_code.isdigit() or len(signal.stock_code) != 6:
        return False, f"잘못된 종목코드: {signal.stock_code}"
    return True, "ok"

@router.post("/receive", response_model=SignalResponse)
async def receive_signal(
    request: Request,
    x_signal_signature: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
    _ip: None = Depends(require_allowed_ip),
):
    """신호 수신 - ALLOWED_IPS에 등록된 IP(Windows PC)만 가능"""
    # 요청 본문 읽기
    body = await request.body()
    body_str = body.decode('utf-8')
    
    # JSON 파싱
    import json
    signal_data = json.loads(body_str)
    
    # signal_id가 없으면 자동 생성
    if 'signal_id' not in signal_data:
        signal_data['signal_id'] = str(uuid.uuid4())
    
    # Pydantic 모델 생성
    signal = TradingSignal(**signal_data)
    
    # 서명 검증
    if x_signal_signature:
        if not verify_signal_signature(body_str, x_signal_signature):
            raise HTTPException(status_code=403, detail="서명 검증 실패")

    existing = await db.execute(
        select(SignalRecord).where(SignalRecord.signal_id == signal.signal_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="중복 신호")

    ok, reason = risk_check(signal)

    record = SignalRecord(
        signal_id=signal.signal_id, stock_code=signal.stock_code,
        stock_name=signal.stock_name, action=signal.action,
        confidence=signal.confidence, reason=signal.reason,
        target_price=signal.target_price,
        executed=False, rejected=not ok,
        reject_reason=reason if not ok else None,
    )
    db.add(record)
    await db.commit()

    if not ok:
        return SignalResponse(accepted=False, signal_id=signal.signal_id, message=reason)

    # ──── 키움증권 주문 실행 ────
    order_result = await kiwoom_bridge.send_order(signal, db)
    
    if not order_result["success"]:
        record.rejected = True
        record.reject_reason = order_result["message"]
        await db.commit()
        return SignalResponse(accepted=False, signal_id=signal.signal_id, 
                            message=f"주문 실패: {order_result['message']}")

    record.executed = True
    await db.commit()

    return SignalResponse(accepted=True, signal_id=signal.signal_id,
                          message=order_result["message"])

@router.post("/callback")
async def signal_callback(
    data: dict,
    _ip: None = Depends(require_allowed_ip),
    db: AsyncSession = Depends(get_db),
):
    """키움 브릿지 체결 결과 수신 - ALLOWED_IPS만 가능"""
    result = await db.execute(
        select(SignalRecord).where(SignalRecord.signal_id == data.get("signal_id"))
    )
    record = result.scalar_one_or_none()
    if record:
        record.executed = data.get("status") == "DONE"
        await db.commit()
    return {"ok": True}

@router.get("/list")
async def list_signals(limit: int = 50, db: AsyncSession = Depends(get_db), _=Depends(require_session)):
    """신호 목록 (로그인 필요)"""
    from database import TradeRecord
    signals = (await db.execute(
        select(SignalRecord).order_by(SignalRecord.created_at.desc()).limit(limit)
    )).scalars().all()

    # signal_id → 체결가 매핑
    sids = [s.signal_id for s in signals]
    trades = (await db.execute(
        select(TradeRecord).where(TradeRecord.signal_id.in_(sids))
    )).scalars().all()
    executed_price = {t.signal_id: t.price for t in trades}

    return [
        {
            "signal_id":     r.signal_id,
            "created_at":    r.created_at.isoformat(),
            "stock_code":    r.stock_code,
            "stock_name":    r.stock_name,
            "action":        r.action,
            "confidence":    r.confidence,
            "reason":        r.reason,
            "target_price":  r.target_price,
            "executed_price": executed_price.get(r.signal_id),
            "executed":      r.executed,
            "rejected":      r.rejected,
            "reject_reason": r.reject_reason,
        }
        for r in signals
    ]
