# syntax=docker/dockerfile:1
# Front-end Next.js. O destino de /api/* é fixado no build pelo SOCIALTRADE_API_URL.
FROM node:24-bookworm-slim
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN --mount=type=secret,id=ca_bundle,required=false \
    if [ -s /run/secrets/ca_bundle ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/ca_bundle npm_config_cafile=/run/secrets/ca_bundle; fi; \
    npm ci --no-audit --no-fund
COPY frontend ./
ARG SOCIALTRADE_API_URL=http://api:8000
ENV SOCIALTRADE_API_URL=${SOCIALTRADE_API_URL} NODE_ENV=production
RUN npm run build && chown -R node:node .next
USER node
EXPOSE 3000
CMD ["npx", "next", "start", "--hostname", "0.0.0.0", "--port", "3000"]
