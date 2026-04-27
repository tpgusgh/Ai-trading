# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

## 트레이딩 스킬

- **스킬 파일:** `skills/trading-skill.md`
- **서버:** `https://api.mieung.kr`
- **스크립트:** `/home/hyunho/openclaw-setup/send_signal.py`
- **환경변수:** `/home/hyunho/openclaw-setup/.env` (SIGNAL_SECRET_KEY 포함)
- **Cron:** 평일 8:50, 9:00~14:50 10분마다 자동 실행

### ⚠️ 트레이딩 서버 API 호출 규칙
`https://api.mieung.kr` 호출 시 **반드시 exec(bash)로 api.sh 사용.**
fetch/HTTP 도구로 직접 호출하면 인증 헤더가 없어서 401 발생.

```bash
# 올바른 방법
bash /home/hyunho/openclaw-setup/api.sh /kiwoom/account

# 잘못된 방법 (절대 하지 말 것)
# fetch("https://api.mieung.kr/kiwoom/account")  ← 401
# curl https://api.mieung.kr/kiwoom/account       ← 401
```

---

Add whatever helps you do your job. This is your cheat sheet.
