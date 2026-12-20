# ---------------------------------------------------------------
# Frontend - multi-stage build
#   Stage 1 (build): compile the React app to static files with Node
#   Stage 2 (serve): serve those files with nginx; nginx also reverse-proxies
#                    /api/dev/* and /api/prod/* to the two Flask backends
# Final image contains only nginx + static files (no Node, no node_modules).
# ---------------------------------------------------------------

# ---------- Stage 1: build ----------
FROM node:20-alpine AS build
WORKDIR /app

# Install dependencies first (cached unless package.json changes)
COPY package*.json ./
RUN npm install --no-audit --no-fund

COPY public ./public
COPY src ./src
# react-scripts 5 + a freshly resolved eslint-plugin-jest (no lockfile in the
# source repo) fails with 'Environment key "jest/globals" is unknown'.
# Linting is not needed to produce the production bundle, so skip it.
ENV DISABLE_ESLINT_PLUGIN=true \
    GENERATE_SOURCEMAP=false
RUN npm run build

# ---------- Stage 2: serve ----------
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html

EXPOSE 3000

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=5 \
  CMD wget -qO- http://127.0.0.1:3000/nginx-health || exit 1

CMD ["nginx", "-g", "daemon off;"]
