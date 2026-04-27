# 키움 AI 자동매매 시스템

라즈베리파이에서 돌아가는 한국 주식 자동매매 시스템이에요. AI(오픈클로/Claude)가 종목을 분석해서 신호를 보내면, 백엔드가 키움증권 REST API로 주문을 넣고, 웹 대시보드에서 실시간으로 확인할 수 있어요.

> ⚠️ **투자 책임은 본인에게 있습니다.** 모의투자(`DEMO_MODE=true`)에서 충분히 검증한 뒤 실전으로 넘어가세요.

---

## 구성

```
Ai-trading/
├── trading-server/      # FastAPI 백엔드 (포트 8000) — 키움 API 연동, 신호 수신, DB
├── trading-frontend/    # React 대시보드 (포트 3000) — 실시간 잔고/체결/손익
└── openclaw-setup/      # AI 분석가(오픈클로) 스킬 + 신호 전송 스크립트
```

전체 흐름:

```
오픈클로(AI) ──분석──▶ send_signal.py ──HMAC 서명──▶ /signal/receive
                                                          │
                                                          ▼
                                                  키움 REST API ──▶ 체결
                                                          │
                                                          ▼
                                                   React 대시보드
```

---

## 사전 준비

| 항목 | 비고 |
|------|------|
| 라즈베리파이 (또는 Linux 서버) | Python 3.10+, Node.js 20+ |
| 키움증권 OpenAPI 계정 | https://openapi.kiwoom.com 에서 `appkey` / `secret` 발급 |
| 모의투자 계좌 | 키움 홈페이지에서 모의투자 신청 (8자리 계좌번호) |
| (선택) Cloudflare Tunnel | 외부에서 대시보드 접속할 때 |
| (선택) 오픈클로 / Claude | 자동 분석을 맡길 AI 에이전트 |

---

## 1. 백엔드(trading-server) 설치

```bash
cd trading-server
chmod +x setup.sh
./setup.sh
```

`setup.sh`가 자동으로:
- Python 가상환경(`venv/`) 생성
- `requirements.txt` 의존성 설치
- `.env.example` → `.env` 복사 + `SIGNAL_SECRET_KEY` 자동 생성

### .env 설정 (필수)

`trading-server/.env`를 열어서 아래 값을 채우세요.

```env
# --- 보안 ---
ALLOWED_IPS=127.0.0.1,192.168.1.10        # /signal/receive 호출 허용 IP
SIGNAL_SECRET_KEY=<setup.sh가 자동 생성함>   # 오픈클로 .env와 동일해야 함
SESSION_SECRET=<openssl rand -hex 32>      # 대시보드 JWT 키
DASHBOARD_PASSWORD=<로그인 비밀번호>

# --- 프론트 도메인 (CORS) ---
FRONTEND_ORIGIN=http://localhost:3000      # 또는 Cloudflare 도메인

# --- 서버 ---
SERVER_HOST=0.0.0.0
SERVER_PORT=8000

# --- 모의투자 / 실전 ---
DEMO_MODE=true                              # 처음엔 무조건 true 권장
KIWOOM_APPKEY=<키움 발급>
KIWOOM_SECRET=<키움 발급>
KIWOOM_ACCOUNT_NO=<8자리 계좌번호>
KIWOOM_ACCOUNT_PRODUCT_CODE=01
KIWOOM_API_URL=https://mockapi.kiwoom.com  # 실전: https://api.kiwoom.com
```

### 실행

```bash
source venv/bin/activate
python main.py
```

확인:
- API 문서: http://localhost:8000/docs
- 헬스체크: http://localhost:8000/health
- 계좌 잔고: http://localhost:8000/kiwoom/account

전체 API는 [trading-server/API.md](trading-server/API.md) 참고.

---

## 2. 프론트엔드(trading-frontend) 설치

```bash
cd trading-frontend
chmod +x setup_frontend.sh
./setup_frontend.sh    # Node.js 설치 + npm install + 빌드
```

### .env 설정

`trading-frontend/.env`를 만들어서 백엔드 주소를 지정하세요.

```env
# 같은 PC에서 개발할 땐 비워두면 package.json proxy 사용
# REACT_APP_API_URL=http://192.168.1.10:8000
REACT_APP_API_URL=https://your-api-domain.example.com
```

### 실행

```bash
# 개발 모드 (포트 3000)
npm start

# 또는 프로덕션 빌드 → nginx로 서빙
npm run build
sudo cp -r build/* /var/www/html/
```

접속: http://localhost:3000 → `DASHBOARD_PASSWORD`로 로그인

---

## 3. 오픈클로(openclaw-setup) 설정 — 선택

AI한테 자동 분석을 맡기고 싶을 때만 설정하세요. 백엔드/프론트만 있어도 수동 신호 전송은 가능합니다.

### 의존성

```bash
cd openclaw-setup
pip install httpx python-dotenv
```

### .env 설정

`openclaw-setup/.env.example`을 복사해서 채우세요.

```env
TRADING_SERVER_URL=https://api.mieung.kr     # 또는 http://192.168.1.10:8000
SIGNAL_SECRET_KEY=<백엔드 .env와 동일한 키>    # ← 가장 중요!
DISCORD_BOT_TOKEN=<디스코드 알림용, 선택>
DISCORD_USER_ID=<선택>
```

> **⚠️ `SIGNAL_SECRET_KEY`는 백엔드와 정확히 일치해야 해요.** 다르면 HMAC 검증 실패로 401이 떨어집니다.

### 스킬 등록 + cron 자동화

```bash
# 오픈클로에 스킬 등록
openclaw skill add ~/openclaw-setup/skills/trading-skill.md

# 평일 장중 자동 실행
openclaw cron add "50 8 * * 1-5"  "trading-skill 실행해서 종목 분석하고 신호 전송해"
openclaw cron add "50 14 * * 1-5" "trading-skill 실행해서 종목 분석하고 신호 전송해"
```

자세한 가이드: [openclaw-setup/설정가이드.md](openclaw-setup/설정가이드.md)

---

## 4. 수동 신호 전송 (테스트)

오픈클로 없이도 신호를 직접 보낼 수 있어요.

```bash
# 삼성전자 1주 매수 (모의투자)
sh trading-server/send_samsung.sh BUY 1 "테스트 매수"

# 또는 Python 스크립트로
cd openclaw-setup
python send_signal.py \
  --code 005930 --name 삼성전자 \
  --action BUY --confidence 0.75 \
  --reason "테스트 신호"
```

---

## 모의투자 → 실전 전환

1. 키움에서 실전 `appkey`/`secret` 재발급
2. `trading-server/.env` 수정
   ```env
   DEMO_MODE=false
   KIWOOM_API_URL=https://api.kiwoom.com
   KIWOOM_ACCOUNT_NO=<실전 계좌번호>
   ```
3. 서버 재시작
4. **소액으로 먼저 테스트**

---

## 보안 체크리스트

- [ ] `.env` 파일이 `.gitignore`에 들어있는지 확인 (이미 포함됨)
- [ ] `ALLOWED_IPS`에 신호 송신 IP만 등록 (와일드카드 X)
- [ ] `SIGNAL_SECRET_KEY`는 32바이트 이상 랜덤
- [ ] `DASHBOARD_PASSWORD`는 충분히 강한 비밀번호
- [ ] 외부 노출 시 Cloudflare Tunnel + HTTPS 강제
- [ ] 키움 `appkey`/`secret`은 절대 커밋하지 말 것

---

## 자주 막히는 부분

| 증상 | 원인 / 해결 |
|------|-------------|
| `/signal/receive` → 401 | `SIGNAL_SECRET_KEY` 백엔드/오픈클로 불일치 |
| `/signal/receive` → 403 | 호출 IP가 `ALLOWED_IPS`에 없음 |
| 주문 거부 (호가 0) | 장외시간 — `target_price` 직접 지정 또는 `order_type=MARKET` |
| 대시보드 CORS 에러 | `FRONTEND_ORIGIN`이 실제 접속 도메인과 다름 |
| 모의투자 일부 API 9000 에러 | 키움 모의투자가 미지원하는 엔드포인트 (정상) |

---

## 참고 문서

- [trading-server/API.md](trading-server/API.md) — 전체 REST API 레퍼런스
- [openclaw-setup/설정가이드.md](openclaw-setup/설정가이드.md) — 오픈클로 연동 상세
- [openclaw-setup/skills/trading-skill.md](openclaw-setup/skills/trading-skill.md) — AI 분석 스킬 정의

---

## 라이선스

개인 프로젝트. 사용 시 본인 책임 하에.
