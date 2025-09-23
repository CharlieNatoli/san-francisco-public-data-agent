#!/bin/sh

# This script replaces the placeholder config.js with actual environment variables at runtime
# This allows us to build once and deploy to multiple environments

# Create config.js with runtime environment variables
cat > /usr/share/nginx/html/config.js << EOF
// Runtime configuration injected at container startup
window._env_ = {
  API_BASE_URL: '${API_BASE_URL:-http://localhost:8080}'
};
EOF

echo "Config.js created with API_BASE_URL: ${API_BASE_URL:-http://localhost:8080}"

# Start nginx using the envsubst command to replace $PORT in nginx config
envsubst '${PORT}' < /etc/nginx/conf.d/default.conf.template > /etc/nginx/conf.d/default.conf

# Start nginx
nginx -g 'daemon off;'