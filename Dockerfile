FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app.py .
COPY 3mf_splitter.py .
COPY templates/ ./templates/
COPY static/ ./static/

# Create directories
RUN mkdir -p input output logs

# Expose port
EXPOSE 5000

# Run application
CMD ["python", "app.py"]
