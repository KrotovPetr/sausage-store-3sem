FROM node:16.20.2-bullseye AS builder

WORKDIR /usr/src/app
COPY package.json package-lock.json ./
# This CSS-only application does not need the optional native node-sass package.
RUN npm ci --legacy-peer-deps --omit=optional --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginxinc/nginx-unprivileged:1.28-alpine

COPY --from=builder --chown=101:101 /usr/src/app/dist/frontend/ /usr/share/nginx/html/
USER 101:101
EXPOSE 8080
