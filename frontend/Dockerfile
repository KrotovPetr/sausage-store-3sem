FROM node:16.20.2-bullseye AS builder

WORKDIR /usr/src/app
COPY package.json package-lock.json ./
# This CSS-only application does not need the optional native node-sass package.
RUN npm ci --legacy-peer-deps --omit=optional --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:1.28-alpine

COPY --from=builder /usr/src/app/dist/frontend/ /usr/share/nginx/html/
EXPOSE 80
