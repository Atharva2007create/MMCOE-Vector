FROM node:24-bookworm-slim AS development
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY --chown=node:node package*.json ./
RUN mkdir -p /app/.next && chown -R node:node /app
USER node
RUN npm ci
COPY --chown=node:node . .
CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0"]
