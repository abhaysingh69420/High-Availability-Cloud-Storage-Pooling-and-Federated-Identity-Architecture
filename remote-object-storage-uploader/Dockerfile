FROM python:3.12-alpine
LABEL description="Blackhole watcher → TorBox API uploader"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY torbox_uploader.py .
RUN addgroup -S uploader && adduser -S uploader -G uploader
USER uploader
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD pgrep -f "torbox_uploader" > /dev/null || exit 1
ENTRYPOINT ["python", "-u", "torbox_uploader.py"]
