# Contexto de build: frontend/. nginx.conf vive en esta misma carpeta.
# Nuxt 4.6 + Vuetify 3.3: Node 20.19+ (mínimo que exige Nuxt 4).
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

# UID numérico: el Pod Security restricted no acepta el nombre nginx.
# En nginx:1.27-alpine ese usuario es 101. El chown de arriba ya cubre pid, cache y logs.
USER 101

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
