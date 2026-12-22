FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
ARG NPM_CONFIG_REGISTRY=https://registry.npmjs.org/
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
RUN apk add --no-cache jq
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY docker-config.sh /docker-entrypoint.d/40-public-config.sh
RUN sed -i 's/\r$//' /docker-entrypoint.d/40-public-config.sh && chmod 755 /docker-entrypoint.d/40-public-config.sh
EXPOSE 80
