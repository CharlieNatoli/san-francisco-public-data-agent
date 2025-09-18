# Multi-stage build for the main application
FROM python:3.11-slim as backend

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY configs.py .
COPY data/ ./data/

# Create directories for runtime data
RUN mkdir -p /app/data/sf_datasets

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Document that we expect port 8080
EXPOSE 8080


# Run the FastAPI application
CMD ["sh", "-c", "echo 'Container started, about to run uvicorn...' && python -c 'import sys; print(f\"Python {sys.version}\")' && echo 'Starting uvicorn now...' && uvicorn src.api:app --host 0.0.0.0 --port ${PORT:-8080} --log-level debug"]
# CMD ["sh", "-c", "uvicorn src.api:app --host 0.0.0.0 --port ${PORT:-8080}"]