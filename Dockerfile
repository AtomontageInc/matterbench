FROM node:22.22.3-bookworm-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.8 /uv /usr/local/bin/uv
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers MB_CONTAINER=1 \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp PATH=/bench/.venv/bin:$PATH
WORKDIR /bench
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 ca-certificates git lua5.4 fonts-liberation \
    libnss3 libnspr4 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxcb1 \
    libxkbcommon0 libx11-6 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxrandr2 \
    libgbm1 libasound2 libpango-1.0-0 libcairo2 && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit --ignore-scripts && npm cache clean --force
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --no-dev --no-install-project --no-python-downloads --python /usr/bin/python3 \
    && playwright install --only-shell chromium
COPY matterbench ./matterbench
COPY tasks ./tasks
COPY suites ./suites
COPY *.md models.json benchmark.json task.schema.json ./
RUN uv sync --frozen --no-cache --no-dev --no-python-downloads --python /usr/bin/python3 \
    && chmod -R a+rX matterbench tasks suites && chmod a+r *.md *.json *.lock *.toml \
    && mkdir -p runs exports ballots site && chown node:node runs exports ballots site
USER node
# The worker must not receive answers, measurements or public trial data.
RUN matterbench validate --catalog-only
ENTRYPOINT ["matterbench"]
CMD ["doctor"]
