# Stage 1: Build the React application
FROM node:18-alpine AS builder

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies (need dev dependencies for build)
RUN npm ci

# Copy all frontend source files
COPY . .

# Build the React app for production
RUN npm run build

# Stage 2: Serve the app with nginx
FROM nginx:alpine

# Install gettext for envsubst command (needed for PORT substitution)
RUN apk add --no-cache gettext

# Remove default nginx config
RUN rm -rf /etc/nginx/conf.d/*

# Copy nginx configuration template
COPY nginx.conf /etc/nginx/conf.d/default.conf.template

# Copy built React app from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy the runtime config file (will be replaced at startup)
COPY public/config.js /usr/share/nginx/html/

# Copy and set up the entrypoint script
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

# Expose port 8080 (Cloud Run will override with PORT env var)
EXPOSE 8080

# Set default PORT for local testing
ENV PORT=8080

# Use our custom entrypoint
ENTRYPOINT ["/docker-entrypoint.sh"]