# PawLink container image.
#
# AI-assisted: written by Claude (Anthropic) at Daniel Cronin's direction and reviewed by him.
# Container practices (test the image you ship, non-root user, health check, gunicorn)
# follow Daniel Trimble's CI/CD examples in modernswdev/examples.
#
#   docker build -t pawlink .
#   docker run -p 8000:8000 -e FLASK_SECRET_KEY=change-me -v pawlink-data:/data pawlink
#
# The `test` stage runs the whole pytest suite inside this image's own Python and
# packages, and the runtime stage copies a marker file out of it. That copy is what
# makes `docker build .` fail when a test fails: BuildKit skips any stage the final
# image doesn't depend on, so without it the tests would silently never run.

FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM base AS test
COPY . .
RUN python -m pytest -q && touch /tmp/tests-passed

FROM base AS runtime
COPY --from=test /tmp/tests-passed /tmp/tests-passed
# Run as an unprivileged user; it owns only the database volume and Flask's instance folder
RUN useradd --create-home --uid 10001 pawlink \
    && mkdir -p /data /app/instance \
    && chown pawlink:pawlink /data /app/instance
COPY app ./app
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
USER pawlink
ENV FLASK_DATABASE=/data/pawlink.sqlite
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"
ENTRYPOINT ["docker-entrypoint.sh"]
