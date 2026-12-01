# syntax=docker/dockerfile:1
# Executor da validação completa (npm run test:all) com as versões da CI:
# Python 3.12, Node.js 24 e o Chromium do Playwright fixado em frontend/package.json.
FROM node:24-bookworm-slim AS node
FROM python:3.12-slim-bookworm AS python
FROM mcr.microsoft.com/playwright:v1.64.1-noble
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -sf /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
# Python 3.12 oficial (base bookworm: OpenSSL 3.0, compatível com o Ubuntu 24.04), sem depender do apt.
COPY --from=python /usr/local/bin/python3.12 /usr/local/bin/python3.12
COPY --from=python /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=python /usr/local/lib/libpython3.12.so.1.0 /usr/local/lib/
RUN ldconfig && ln -sf /usr/local/bin/python3.12 /usr/local/bin/python3
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NEXT_TELEMETRY_DISABLED=1 SOCIALTRADE_TEST_PYTHON=/opt/venv/bin/python CI=1
WORKDIR /workspace
COPY requirements.txt requirements-dev.txt ./
RUN --mount=type=secret,id=ca_bundle,required=false \
    if [ -s /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi; \
    python3.12 -m venv /opt/venv && /opt/venv/bin/pip install -r requirements-dev.txt
COPY frontend/package.json frontend/package-lock.json ./frontend/
RUN --mount=type=secret,id=ca_bundle,required=false \
    if [ -s /run/secrets/ca_bundle ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca_bundle npm_config_cafile=/run/secrets/ca_bundle; fi; \
    cd frontend && npm ci --no-audit --no-fund
COPY . .
WORKDIR /workspace/frontend
CMD ["npm", "run", "test:all"]
