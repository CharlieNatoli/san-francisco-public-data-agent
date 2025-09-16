# SF Open Data Analysis Bot

A full-stack application for analyzing San Francisco public data using an AI agent.

## Project Structure

```
sf_open_data_analysis_bot/
├── frontend/          # React frontend application
├── src/              # Python backend with FastAPI
├── data/             # Data storage
└── notebooks/        # Jupyter notebooks for testing
```

## Setup Instructions

You can run this application either with Docker (recommended) or without Docker.

### Option 1: Running with Docker (Recommended)

#### Prerequisites for Docker
- Docker Desktop installed and running
- Docker Compose (included with Docker Desktop)

#### Docker Setup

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

3. Build and start all services:
```bash
docker-compose up --build
```

This will start:
- Backend API at http://localhost:8000
- Frontend at http://localhost:5173
- The sandbox environment for code execution (managed dynamically)

4. To run in detached mode (background):
```bash
docker-compose up -d --build
```

5. To stop all services:
```bash
docker-compose down
```

6. To rebuild after code changes:
```bash
docker-compose up --build
```

#### Docker Development Tips

- View logs: `docker-compose logs -f [service-name]`
- Access a running container: `docker-compose exec app bash`
- Rebuild a specific service: `docker-compose build app`
- Remove all containers and volumes: `docker-compose down -v`

### Option 2: Running without Docker

#### Prerequisites
- Python 3.11+
- Node.js 16+
- npm or yarn
- Docker (still required for sandbox code execution)

#### Backend Setup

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
uvicorn src.api:app --reload --port 8000
```

The backend API will be available at http://localhost:8000
API documentation: http://localhost:8000/docs

#### Frontend Setup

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

The frontend will open automatically at http://localhost:5173

## Usage

1. Ensure both backend and frontend servers are running
2. Open http://localhost:5173 in your browser
3. Ask questions about San Francisco public data
4. The agent will stream responses with data analysis insights

## Features

- Real-time streaming responses using Server-Sent Events (SSE)
- Interactive chat interface
- Tool call visualization
- Data analysis capabilities for SF public datasets
- Conversation threading support