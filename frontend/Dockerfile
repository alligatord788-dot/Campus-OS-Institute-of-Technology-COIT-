# Campus OS web app. Build from the frontend folder:
#   docker build --build-arg BACKEND_URL=http://api:8000 -t campus-os-web frontend
FROM node:22-slim AS build
WORKDIR /app
RUN npm install -g pnpm@10 --silent
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# /api/* is proxied to this address; it is baked in at build time.
ARG BACKEND_URL=http://api:8000
ENV BACKEND_URL=$BACKEND_URL NEXT_TELEMETRY_DISABLED=1
RUN pnpm build

FROM node:22-slim
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000
COPY --from=build /app ./
USER node
EXPOSE 3000
CMD ["sh", "-c", "node_modules/.bin/next start -p ${PORT:-3000}"]
