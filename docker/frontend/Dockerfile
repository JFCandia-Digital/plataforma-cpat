# Contexto de build: frontend/. El workflow copia docker/frontend/nginx.conf
# a frontend/nginx.conf antes de construir, porque COPY no sale del contexto.
# Nuxt 3.7 + Vuetify 3.3: Node 20 (prod). Node 22+ resuelve sass 1.10x y llena el build de Deprecation Warning.
FROM node:20.19-alpine AS builder

WORKDIR /app

COPY package.json yarn.lock ./
RUN yarn install --ignore-engines

COPY . .
RUN yarn generate

FROM nginx:1.27-alpine

RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=builder /app/.output/public /usr/share/nginx/html

RUN chown -R nginx:nginx /usr/share/nginx/html \
    && chown -R nginx:nginx /var/cache/nginx \
    && chown -R nginx:nginx /var/log/nginx \
    && touch /var/run/nginx.pid \
    && chown nginx:nginx /var/run/nginx.pid

USER nginx

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
