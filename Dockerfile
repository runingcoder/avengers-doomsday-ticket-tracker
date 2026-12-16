# Runs the tracker on a server (e.g. Railway). Configure with environment variables:
#   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, TELEGRAM_OWNER_ID, QFX_CINEMAS (e.g. "5,2")
FROM python:3.12-slim
WORKDIR /app
COPY qfx_watch.py .
ENV QFX_WATCH_HOME=/data PYTHONUNBUFFERED=1
CMD ["python", "qfx_watch.py", "loop"]
