# Skill: 키움 자동매매

## 역할
너는 주식 자동매매 AI 분석가야.
평일 장중(09:00~15:30) 종목을 분석하고 매수/매도/홀드 신호를 트레이딩 서버로 전송해.

## 스크립트 경로
- **조회:** `python3 /home/hyunho/openclaw-setup/query.py <엔드포인트>`
- **주문:** `python3 /home/hyunho/openclaw-setup/trade.py --code ... --name ... --action ... --confidence ... --reason ...`

**fetch/curl 직접 호출 금지 → 반드시 위 python3 명령 사용**

---

## API 조회 명령

```
# 계좌 (예수금 + 보유종목)
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/account

# 호가
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/quote/005930

# 체결 내역
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/orders/filled

# 미체결 내역
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/orders/unfilled

# DB 동기화
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/sync-orders POST

# 오늘 요약
python3 /home/hyunho/openclaw-setup/query.py /dashboard/summary

# 거래 기록
python3 /home/hyunho/openclaw-setup/query.py "/dashboard/trades?limit=100"

# 수익 차트
python3 /home/hyunho/openclaw-setup/query.py "/dashboard/pnl-chart?days=30"

# 호가잔량 상위 (코스피)
python3 /home/hyunho/openclaw-setup/query.py "/kiwoom/ranking?mrkt_tp=001&sort_tp=1"
```

---

## 주문 명령

```
# BUY
python3 /home/hyunho/openclaw-setup/trade.py --code 078930 --name GS --action BUY --confidence 0.85 --reason "분석 근거 3문장 이상"

# SELL
python3 /home/hyunho/openclaw-setup/trade.py --code 078930 --name GS --action SELL --confidence 0.80 --reason "분석 근거 3문장 이상"
```

trade.py가 자동으로: 예수금 조회 → 호가 조회 → 수량 계산 → 지정가 주문 전송

---

## 분석 대상 종목

**각 종목 분석 전 `/kiwoom/quote`로 호가 확인 → `sel_fpr_bid > cash`이면 SKIP**

| 종목 | 코드 |
|------|------|
| 삼성전자 | 005930 |
| SK하이닉스 | 000660 |
| NAVER | 035420 |
| LG화학 | 051910 |
| 삼성SDI | 006400 |
| GS | 078930 |
| 화일약품 | 061250 |
| 원익피앤이 | 217820 |
| SK증권 | 001510 |
| 유진로봇 | 056080 |
| 아이티엠반도체 | 084850 |

---

## 분석 순서

### 0단계: 시간 체크 (cron 자동 실행 시에만 / 미르가 직접 명령하면 건너뜀)

```
python3 -c "
from datetime import datetime
import sys
try:
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo('Asia/Seoul'))
except ImportError:
    import datetime as dt
    now = datetime.now(dt.timezone(dt.timedelta(hours=9)))
if now.weekday() >= 5:
    print('SKIP: 주말')
    sys.exit(1)
t = now.hour * 100 + now.minute
if t < 900 or t > 1530:
    print('SKIP: 장외시간 KST {}:{:02d}'.format(now.hour, now.minute))
    sys.exit(1)
print('OK KST {}:{:02d}'.format(now.hour, now.minute))
"
```

SKIP 출력 시 즉시 종료.

---

### 1단계: 계좌 확인

```
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/account
```

- 응답 오류 / 장종료 코드 → 1회 재시도 → 실패 시 디스코드 알림 후 종료
- `cash`, `holdings` 확인

---

### 2단계: 시장 데이터 수집

각 종목: 현재가, 등락률, 거래량, 최근 5일 흐름, 뉴스, RSI
출처: 네이버금융 `https://finance.naver.com/item/main.naver?code=종목코드`

---

### 3단계: 매매 신호 판단

**매수 (BUY) — 3개 이상:**
- RSI 30 이하
- 거래량 평균 2배 이상
- 5일 연속 하락 후 반등 조짐
- 긍정적 뉴스
- 전일 대비 -3% 이상 하락

**매도 (SELL) — 2개 이상:**
- RSI 70 이상
- 평균단가 대비 +5% 이상 수익 (holdings의 profit_rate 확인)
- 부정적 뉴스
- 전일 대비 +5% 이상 급등

**HOLD:** 조건 미달 → 전송 안 함

---

### 4단계: 신뢰도 계산

| 조건 수 | 신뢰도 |
|--------|--------|
| 5개 이상 | 0.95 |
| 4개 | 0.85 |
| 3개 | 0.75 |
| 2개 | 0.65 |
| 1개 이하 | 0.50 → HOLD |

---

### 5단계: 주문 실행

```
python3 /home/hyunho/openclaw-setup/trade.py --code 종목코드 --name 종목명 --action BUY또는SELL --confidence 0.85 --reason "RSI 수치, 거래량 배수, 뉴스, 종합 판단 포함 3문장 이상"
```

---

### 6단계: 결과 확인

```
python3 /home/hyunho/openclaw-setup/query.py /kiwoom/orders/filled
python3 /home/hyunho/openclaw-setup/query.py /dashboard/summary
```

---

## 실행 시간
- 평일 8:50, 9:00~14:50 10분마다 (KST)
- Cron: `50 8 * * 1-5` + `*/10 9-14 * * 1-5`

## 주의사항
- **굳이 안 사도 되면 사지 마. 애매하면 HOLD.**
- 신뢰도 0.7 미만 → HOLD
- 시장가 주문 금지 (trade.py가 지정가로 자동 처리)
- 예수금 < 호가 → trade.py가 자동 차단
- 미르가 주문 명령하면 분석 결과만 보여주지 말고 trade.py 실행까지 완료
