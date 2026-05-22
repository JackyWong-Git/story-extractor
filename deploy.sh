#!/bin/bash
# Deploy Story Extractor to Alibaba Cloud ECS (Ubuntu 22.04 / CentOS 7)
# Run this script on the ECS instance as root or with sudo.

set -e

echo "=== Installing Docker ==="
if command -v apt-get &> /dev/null; then
    apt-get update && apt-get install -y docker.io docker-compose-v2
elif command -v yum &> /dev/null; then
    yum install -y docker docker-compose
    systemctl start docker
fi

systemctl enable docker

echo "=== Setting up project ==="
mkdir -p /opt/story-extractor
cd /opt/story-extractor

# Copy project files to server (if running locally, scp them first)
# Or clone from your git repo

echo "=== Creating .env ==="
if [ -f .env ]; then
    echo ".env already exists, skipping."
else
    cat > .env << 'ENVEOF'
DATABASE_URL=postgresql+asyncpg://story:story123@postgres:5432/story_extractor
DEEPSEEK_API_KEY=sk-your-deepseek-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
FEISHU_APP_ID=cli_xxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxx
ENVEOF
    echo ".env created with placeholder values. Edit it with real credentials."
fi

echo "=== Starting services ==="
docker compose -f docker-compose.prod.yml up -d --build

echo "=== Waiting for startup ==="
sleep 10

echo "=== Checking status ==="
docker compose -f docker-compose.prod.yml ps
curl -s http://localhost:8000/api/v1/health

echo ""
echo "=== Deployment complete ==="
echo "Public URL: http://$(curl -s ifconfig.me):8000"
echo "Feishu webhook: http://YOUR_SERVER_IP:8000/api/v1/feishu/webhook"
echo ""
echo "Next steps:"
echo "1. Configure security group to allow port 8000"
echo "2. (Recommended) Set up Nginx reverse proxy + SSL"
echo "3. Update Feishu event subscription URL"
