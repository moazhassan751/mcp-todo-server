FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY server.py .

# Expose the default MCP SSE port (used by Smithery)
EXPOSE 8000

# Run the server in SSE mode for remote access
CMD ["python", "server.py"]
