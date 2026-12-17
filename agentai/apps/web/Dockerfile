FROM node:22-bookworm-slim AS pdf-system
WORKDIR /app
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/agentai-browsers
COPY pdf/package.json ./pdf/package.json
RUN npm install --prefix pdf --omit=dev --ignore-scripts --no-audit --no-fund \
    && node pdf/node_modules/playwright-core/cli.js install --with-deps --only-shell chromium \
    && apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core fonts-liberation poppler-utils \
    && rm -rf /var/lib/apt/lists/* \
    && chmod -R a+rX /opt/agentai-browsers

FROM pdf-system AS checked
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run check && node --test tests/stage2.test.mjs tests/stage3.test.mjs tests/stage3-proxy.test.mjs tests/stage5*.test.mjs tests/stage6*.test.mjs tests/stage7*.test.mjs tests/stage8*.test.mjs tests/stage9a*.test.mjs tests/stage9b*.test.mjs tests/stage9c*.test.mjs tests/stage10*.test.mjs tests/stage11*.test.mjs tests/stage12a*.test.mjs tests/stage12b*.test.mjs tests/stage12d*.test.mjs tests/stage13a*.test.mjs tests/stage13b*.test.mjs tests/stage14a*.test.mjs tests/stage14b*.test.mjs tests/stage15*.test.mjs tests/stage17*.test.mjs tests/internet*.test.mjs tests/generator-curriculum*.test.mjs tests/exam*.test.mjs tests/cke-bank.test.mjs tests/cke-work.test.mjs tests/math-presentation.test.mjs
RUN npm run build
RUN node scripts/pdf-smoke.mjs

FROM pdf-system AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
COPY --from=checked --chown=node:node /app ./
USER node
EXPOSE 3000
CMD ["node", "node_modules/next/dist/bin/next", "start", "--hostname", "0.0.0.0", "--port", "3000"]
