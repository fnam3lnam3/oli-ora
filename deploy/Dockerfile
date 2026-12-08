# Build from the repository root: docker build -f deploy/Dockerfile -t ora-router .
FROM python:3.13-slim
WORKDIR /app
COPY requirements.lock pyproject.toml ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY ora_router ./ora_router
RUN useradd --system --uid 10001 ora && mkdir /data && chown ora /data
USER ora
VOLUME /data
EXPOSE 8788
# Mount the config at /config/config.toml; set server.host = "0.0.0.0" and server.ledger = "/data/ledger.sqlite3".
CMD ["python", "-m", "ora_router", "serve", "--config", "/config/config.toml"]
