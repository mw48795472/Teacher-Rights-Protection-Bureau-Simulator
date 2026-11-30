# 교권보호국 시뮬레이터 (Streamlit) 실행용 이미지
# 빌드:  docker build -t teacher-sim .
# 실행:  docker run --rm -p 8501:8501 --env-file .env teacher-sim
# 자세한 안내: docs/DOCKER.md
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 패키지를 먼저 설치해 두면 코드만 바뀌었을 때 다시 빌드가 빨라진다
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# 앱이 실행 중에 캐시를 쓰는 폴더를 미리 만들고, root가 아닌 사용자로 실행
RUN mkdir -p data/processed data/raw data/uploads \
    && useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4).status == 200 else 1)"

CMD ["streamlit", "run", "app/Home.py", \
     "--server.address=0.0.0.0", "--server.port=8501", \
     "--server.headless=true", "--browser.gatherUsageStats=false"]
