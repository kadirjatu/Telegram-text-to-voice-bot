# Mini App API server -- deployable standalone on Railway as its own service.
#
# This service lives inside a pnpm workspace monorepo and depends on sibling
# workspace packages (lib/api-zod, lib/db), so the Docker BUILD CONTEXT must
# be the repository root, not this folder. In Railway, set:
#   Dockerfile Path:     artifacts/api-server/Dockerfile
#   Docker Build Context: . (repo root)
#
# It listens on the PORT env var that Railway injects automatically -- no
# hardcoded port.

FROM node:24-slim

RUN corepack enable

WORKDIR /app

# Copy the whole workspace (needed so pnpm can resolve workspace:* deps).
COPY . .

RUN pnpm install --frozen-lockfile
RUN pnpm --filter @workspace/api-server run build

WORKDIR /app/artifacts/api-server

ENV NODE_ENV=production

CMD ["node", "--enable-source-maps", "dist/index.mjs"]
