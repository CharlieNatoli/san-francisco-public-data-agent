# SF Open Data Analysis Bot

A full-stack application for analyzing San Francisco public data using an AI agent.

To see the tool live, go to: https://agent-frontend-782047842008.us-west1.run.app/

## Project Structure

```
sf_open_data_analysis_bot/
├── frontend/          # React frontend application
├── src/              # Python backend with FastAPI
├── data/             # Data storage
└── notebooks/        # Jupyter notebooks for testing
```

## Setup Instructions

### Backend Setup

#### Option A: Running Backend with Docker (Recommended)

##### Prerequisites
- Docker Desktop installed and running
- Docker Compose (included with Docker Desktop)

##### Steps

1. Clone the repository and navigate to the project root:
```bash
git clone <repository-url>
cd sf_open_data_analysis_bot
```

2. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys (OPENAI_API_KEY, ANTHROPIC_API_KEY, PINECONE_API_KEY, etc.)
```

3. Start the backend service:
```bash
docker-compose up --build app
```

This will start:
- Backend API at http://localhost:8080
- API documentation at http://localhost:8080/docs
- The sandbox environment for code execution (managed dynamically)

4. To run in detached mode (background):
```bash
docker-compose up -d app
```

5. To stop the backend:
```bash
docker-compose down
```

##### Docker Tips
- View logs: `docker-compose logs -f app`
- Access the container: `docker-compose exec app bash`
- Rebuild after changes: `docker-compose up --build app`

#### Option B: Running Backend without Docker

##### Prerequisites
- Python 3.11+
- Docker (still required for sandbox code execution)

##### Steps

1. Create and activate a Python virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

4. Build the sandbox Docker image (required for code execution):
```bash
docker build -f src/code_execution/Dockerfile.sandbox -t python-sandbox:latest .
```

5. Start the FastAPI server:
```bash
uvicorn src.api:app --reload --port 8080
```

The backend API will be available at:
- http://localhost:8080
- API documentation: http://localhost:8080/docs

### Frontend Setup

#### Prerequisites
- Node.js 16+
- npm or yarn

#### Steps

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:5173

#### Frontend Build for Production

To build the frontend for production deployment:
```bash
npm run build
```

This creates optimized static files in `frontend/dist/` ready for deployment to Firebase Hosting or any static file host.

## Usage

1. Ensure both backend and frontend servers are running
2. Open http://localhost:5173 in your browser
3. Ask questions about San Francisco public data
4. The agent will stream responses with data analysis insights

## Deployment

### Deploy to Google Cloud

Use the included deployment script to deploy the application to Google Cloud Run:

```bash
# Make the script executable (first time only)
chmod +x deploy_to_google.sh

# Run the deployment
./deploy_to_google.sh
```

This script will:
1. Build the Docker image locally
2. Push the image to Google Container Registry
3. Deploy the service to Cloud Run (us-west1 region)
4. Test the deployment with a sample request

**Prerequisites:**
- Google Cloud SDK (`gcloud`) installed and configured
- Docker installed and running
- Proper permissions for GCR and Cloud Run in your GCP project


# Running Tests

```bash
# Run all tests
python run_tests.py

# Verbose output  
python run_tests.py -v

# Install test dependencies
pip install -r test-requirements.txt
```


# Running evals

```
python evals/run_evals.py
```

