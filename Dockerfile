
FROM nginx:alpine

LABEL org.opencontainers.image.source="https://github.com/joaoprf/sre-portfolio"

COPY site/index.html /usr/share/nginx/html/index.html

EXPOSE 80

