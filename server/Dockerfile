# The game's own record of how it is played (docs/log.md). Build from the root of the repository.
FROM node:24-alpine
WORKDIR /app
COPY server/package.json ./
RUN npm install --omit=dev --ignore-scripts --no-audit --no-fund
# Where an address is, to the city: IP Geolocation by DB-IP (https://db-ip.com), CC BY 4.0. Looked up here, on our own machine. Without it the record only lacks the place
RUN for m in $(date +%Y-%m) $(date -d "@$(($(date +%s) - 2678400))" +%Y-%m); do wget -qO- "https://download.db-ip.com/free/dbip-city-lite-$m.mmdb.gz" | gunzip > /app/city.mmdb && [ -s /app/city.mmdb ] && break; done; [ -s /app/city.mmdb ] || rm -f /app/city.mmdb; ls -l /app
COPY server/index.mjs server/stats.html ./
ENV DATA=/data PORT=8080
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD wget --quiet --tries=1 --spider http://127.0.0.1:8080/api/health || exit 1
CMD ["node", "--max-old-space-size=160", "index.mjs"]
