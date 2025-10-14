#!/bin/bash

# Setup script for Iglu nginx configuration
# This script helps set up nginx with SSL certificates for the Iglu application

set -e

echo "🚀 Setting up nginx for Iglu Diabetes Management Application"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Please run this script as root or with sudo${NC}"
    exit 1
fi

# Check if nginx is installed
if ! command -v nginx &> /dev/null; then
    echo -e "${YELLOW}Installing nginx...${NC}"
    apt update
    apt install -y nginx
fi

# Create SSL certificate directory if it doesn't exist
mkdir -p /etc/ssl/certs
mkdir -p /etc/ssl/private

# Generate self-signed SSL certificate if it doesn't exist
if [ ! -f /etc/ssl/certs/nginx-selfsigned.crt ]; then
    echo -e "${YELLOW}Generating self-signed SSL certificate...${NC}"
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout /etc/ssl/private/nginx-selfsigned.key \
        -out /etc/ssl/certs/nginx-selfsigned.crt \
        -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
    echo -e "${GREEN}SSL certificate generated${NC}"
else
    echo -e "${GREEN}SSL certificate already exists${NC}"
fi

# Create nginx log directory if it doesn't exist
mkdir -p /var/log/nginx

# Copy nginx configuration
echo -e "${YELLOW}Installing nginx configuration...${NC}"
cp nginx.conf /etc/nginx/sites-available/iglu

# Enable the site
ln -sf /etc/nginx/sites-available/iglu /etc/nginx/sites-enabled/

# Remove default nginx site if it exists
if [ -f /etc/nginx/sites-enabled/default ]; then
    rm /etc/nginx/sites-enabled/default
    echo -e "${YELLOW}Removed default nginx site${NC}"
fi

# Test nginx configuration
echo -e "${YELLOW}Testing nginx configuration...${NC}"
nginx -t

if [ $? -eq 0 ]; then
    echo -e "${GREEN}Nginx configuration test passed${NC}"
    
    # Restart nginx
    systemctl restart nginx
    systemctl enable nginx
    
    echo -e "${GREEN}✅ Nginx setup complete!${NC}"
    echo ""
    echo -e "${YELLOW}Next steps:${NC}"
    echo "1. Build your frontend: cd frontend && npm run build"
    echo "2. Start your backend: cd backend && python main.py"
    echo "3. Your application will be available at:"
    echo "   - HTTP: http://localhost (redirects to HTTPS)"
    echo "   - HTTPS: https://localhost"
    echo ""
    echo -e "${YELLOW}Note:${NC} This setup uses a self-signed certificate."
    echo "For production, replace with a proper SSL certificate from Let's Encrypt or your CA."
else
    echo -e "${RED}❌ Nginx configuration test failed${NC}"
    exit 1
fi

