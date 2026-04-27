#!/bin/bash
# ================================================
# 라즈베리파이 초기 설치 스크립트
# 실행: chmod +x setup.sh && ./setup.sh
# ================================================

echo "📦 패키지 업데이트..."
sudo apt-get update -q

echo "🐍 Python 가상환경 생성..."
python3 -m venv venv
source venv/bin/activate

echo "📚 의존성 설치..."
pip install -r requirements.txt

echo "🔑 .env 파일 생성..."
if [ ! -f .env ]; then
    cp .env.example .env
    # 시크릿 자동 생성
    SIGNAL_SECRET=$(openssl rand -hex 32)
    sed -i.bak "s/여기에_시크릿키/$SIGNAL_SECRET/" .env
    rm -f .env.bak  # 백업 파일 삭제
    echo "✅ .env 생성 완료"
    echo "⚠️  .env 파일에서 ALLOWED_IPS를 반드시 설정하세요!"
    echo "   예: ALLOWED_IPS=192.168.1.10,192.168.1.11"
else
    echo "⚠️  .env 이미 존재 - 건너뜀"
fi

echo ""
echo "====================================="
echo "✅ 설치 완료!"
echo ""
echo "📌 다음 단계:"
echo "  1. nano .env 에서 설정 확인"
echo "  2. source venv/bin/activate"
echo "  3. python main.py"
echo ""
echo "📌 서버 실행 후 접속:"
echo "  API 문서: http://localhost:8000/docs"
echo "  대시보드: http://localhost:8000/dashboard/summary"
echo ""
echo "📌 모의투자 확인:"
echo "  계좌 상태: GET /dashboard/account"
echo "  보유 종목: GET /dashboard/positions"
echo ""
echo "====================================="
