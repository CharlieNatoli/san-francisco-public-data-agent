#!/bin/bash

# Deploy to Google Cloud Script

echo "🚀 Starting Google Cloud deployment... 🚀"
echo "==============================="

# Build Docker image
echo ""
echo "🔨 Step 1: Building Docker container... 🔨"
docker build -t gcr.io/data-analysis-agent-472416/agent-api .

# Push to Google Container Registry
echo ""
echo "📤 Step 2: Pushing image to GCR... 📤"
docker push gcr.io/data-analysis-agent-472416/agent-api

# Deploy to Cloud Run
echo ""
echo "☁️ Step 3: Deploying to Cloud Run... ☁️"
gcloud run deploy agent-api --image gcr.io/data-analysis-agent-472416/agent-api --region us-west1

# Test the deployment
echo ""
echo "🧪 Step 4: Testing the deployment... 🧪"
curl -X POST https://agent-api-782047842008.us-west1.run.app/agent_chat \
    -H "Content-Type: application/json" \
    -d '{
      "question": "Tell me a joke. Please include 'ANSWERED' in your resp",
      "thread_id": "abc123",
      "stream": true
    }'

echo ""
echo "==============================="
echo "✅ Deployment completed successfully! ✅"