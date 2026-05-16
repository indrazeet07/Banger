FROM python:3.11-slim

# Install ffmpeg (needed by yt-dlp for best audio extraction)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy server
COPY server.py .

# Expose port (Render sets PORT env var automatically)
EXPOSE 10000

# Run with gunicorn for production
CMD gunicorn --bind 0.0.0.0:$PORT --timeout 60 --workers 2 server:app
