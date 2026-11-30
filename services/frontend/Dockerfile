# MarketMatch frontend: the swipe app served by nginx, proxying /api to the API service.
# Build from the repo root:
#   docker build -f services/frontend/Dockerfile -t marketmatch-frontend .
# Unprivileged nginx image: runs as non-root and listens on 8080.
FROM nginxinc/nginx-unprivileged:1.27-alpine

# Where nginx forwards /api/ requests. docker-compose and Kubernetes both use the service name "api".
ENV API_UPSTREAM=http://api:8000

# The unbuilt template has no data baked in, so the page loads everything from /api.
COPY app/template.html /usr/share/nginx/html/index.html
COPY services/frontend/default.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 8080
