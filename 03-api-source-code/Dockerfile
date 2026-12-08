FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home appuser \
    && mkdir /data && chown appuser:appuser /data
COPY finance ./finance
USER appuser
ENV DATABASE_PATH=/data/finance.db PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn finance.api:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-proxy-headers"]
