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

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Backend Setup

1. Create and activate a Python virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install Python dependencies:
```bash
pip install fastapi uvicorn langchain langchain-core
# Add other dependencies as needed
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

4. Start the FastAPI server:
```bash
uvicorn src.api:app --reload --port 8000
```

The backend API will be available at http://localhost:8000
API documentation: http://localhost:8000/docs

### Frontend Setup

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