FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN nice -n 19 npm ci --ignore-scripts --no-audit --no-fund
COPY index.html vite.config.ts tsconfig.json Caddyfile ./
COPY tools ./tools
COPY src ./src
COPY public ./public
# type checks happen before a release is pushed; the server only builds, and lets everything else on the machine go first
RUN nice -n 19 npx vite build && nice -n 19 node tools/release.mjs dist Caddyfile

FROM caddy:2-alpine
COPY --from=build /app/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 CMD wget --quiet --tries=1 --spider http://127.0.0.1/ || exit 1
