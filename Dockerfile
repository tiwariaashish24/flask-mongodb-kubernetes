FROM python:3.10-slim

# Runtime defaults: unbuffered logs, no .pyc files, and no pip cache.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create a dedicated non-root system user and group (fixed UID/GID).
RUN groupadd --system --gid 10001 appgroup \
    && useradd --system --uid 10001 --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser

# Install dependencies before copying app source for better Docker layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the required application file owned by the non-root user.
COPY --chown=appuser:appgroup app.py .

# Drop root privileges before running the service.
USER appuser

EXPOSE 5000

# Ensure Gunicorn receives SIGTERM directly for graceful worker shutdown.
STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3).read()"]

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--graceful-timeout", "30", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
