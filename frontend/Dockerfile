FROM node:24-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:24-slim AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# Static export: plain HTML/CSS/JS in /app/out (no Node server at run time)
RUN npm run build

# nginx serves the static files and forwards /api/* to the FastAPI container (same origin, so the
# httpOnly auth cookie works) - the same job Render's rewrite rule does in production.
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/out /usr/share/nginx/html
EXPOSE 3000
