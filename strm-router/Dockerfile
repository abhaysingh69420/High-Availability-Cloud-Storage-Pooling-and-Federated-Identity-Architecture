###############################################################################
# strm-router — Lightweight .strm File Router
# Base: python:3.12-alpine (~50MB) for minimal footprint on CX22
###############################################################################

FROM python:3.12-alpine

LABEL maintainer="media-server-infra"
LABEL description="Watches TorBox output and routes .strm files to tiered libraries"

# Install inotify support (required by watchdog on Linux)
RUN apk add --no-cache gcc musl-dev linux-headers

WORKDIR /app

# Install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Remove build dependencies to shrink final image
RUN apk del gcc musl-dev linux-headers

# Copy application
COPY strm_router.py .

# Create non-root user
RUN addgroup -S router && adduser -S router -G router
USER router

# Health check — verify the Python process is running
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD pgrep -f "strm_router" > /dev/null || exit 1

ENTRYPOINT ["python", "-u", "strm_router.py"]
