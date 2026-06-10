FROM nginx:1.27-alpine

RUN rm /etc/nginx/conf.d/default.conf

COPY nginx.conf    /etc/nginx/nginx.conf
COPY proxy_params  /etc/nginx/proxy_params

# Validate config on build
RUN nginx -t

EXPOSE 80 443

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q --spider http://localhost/health/ || exit 1
