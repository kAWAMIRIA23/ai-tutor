FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r learning-agent/requirements.txt

# Install frontend dependencies and build (optional - only if you want to serve frontend from FastAPI)
# Uncomment below if you want to build the React frontend
# WORKDIR /app/learning-agent/ai-study-buddy
# RUN npm install
# RUN npm run build
# WORKDIR /app

# Expose port
EXPOSE 7860

# Set environment variables for HF Spaces
ENV PYTHONUNBUFFERED=1
ENV PORT=7860
ENV HOST=0.0.0.0

# Run the app
CMD ["python", "app.py"]
