FROM python:3.15-slim

WORKDIR /app

# Debian security fixes reach the base image days after they ship.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# pip is unused at runtime and its vendored dependencies carry CVEs: add
# packages to requirements.txt and rebuild instead.
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip \
    && chown 1000:1000 /app

COPY --chown=1000:1000 . .

# 1000 matches the usual host uid, so the docker-compose bind mount stays
# writable for the SQLite fallback.
USER 1000:1000

EXPOSE 8000

# The API on 8000 and, with MCP_ENABLED, the night loop MCP server on 8001 (app/serve.py).
EXPOSE 8001

CMD ["python", "-m", "app.serve"]
