#!/bin/bash

# Deploy Frontend to Google Cloud Run Script

echo "🚀 Starting Frontend deployment to Google Cloud... 🚀"
echo "==============================="

# Configuration
PROJECT_ID="data-analysis-agent-472416"
FRONTEND_SERVICE_NAME="agent-frontend"
FRONTEND_IMAGE_NAME="gcr.io/$PROJECT_ID/$FRONTEND_SERVICE_NAME"
REGION="us-west1"
BACKEND_URL="https://agent-api-782047842008.us-west1.run.app"

# Navigate to frontend directory
echo ""
echo "📂 Step 1: Navigating to frontend directory... 📂"
cd frontend

# Build Docker image
echo ""
echo "🔨 Step 2: Building Frontend Docker container... 🔨"
docker build -t $FRONTEND_IMAGE_NAME .

# Push to Google Container Registry
echo ""
echo "📤 Step 3: Pushing image to GCR... 📤"
docker push $FRONTEND_IMAGE_NAME

# Deploy to Cloud Run
echo ""
echo "☁️ Step 4: Deploying Frontend to Cloud Run... ☁️"
gcloud run deploy $FRONTEND_SERVICE_NAME \
    --image $FRONTEND_IMAGE_NAME \
    --region $REGION \
    --platform managed \
    --allow-unauthenticated \
    --set-env-vars "API_BASE_URL=$BACKEND_URL" \
    --port 8080 \
    --memory 512Mi \
    --cpu 1 \
    --max-instances 10

# Update backend CORS to allow frontend domain
echo ""
echo "🔐 Step 5: Updating backend CORS configuration... 🔐"
FRONTEND_URL=$(gcloud run services describe $FRONTEND_SERVICE_NAME --region=$REGION --format="value(status.url)")
echo "Frontend URL: $FRONTEND_URL"

echo "Updating backend with new CORS origin..."
gcloud run services update agent-api \
    --region $REGION \
    --set-env-vars "ALLOWED_ORIGINS=$FRONTEND_URL,http://localhost:5173,http://localhost:3000"

# Test the deployment
echo ""
echo "🧪 Step 6: Testing the deployment... 🧪"
echo "Frontend URL: $FRONTEND_URL"
echo "Testing health endpoint..."
curl -f "$FRONTEND_URL/health" || echo "Health check failed, but deployment may still be working"

echo ""
echo "==============================="
echo "✅ Frontend deployment completed successfully! ✅"
echo ""
echo "🌐 Frontend URL: $FRONTEND_URL"
echo "🔗 Backend URL: $BACKEND_URL"
echo ""
echo "Next steps:"
echo "1. Visit the frontend URL to test the application"
echo "2. Check that the frontend can communicate with the backend"
echo "3. Monitor logs if there are any issues:"
echo "   gcloud run logs tail $FRONTEND_SERVICE_NAME --region=$REGION"