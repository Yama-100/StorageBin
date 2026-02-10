# Use official Python image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Copy requirements first to leverage caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port (Render sets PORT env variable, but good to document)
EXPOSE 8000

# Command to run the application
# Use 0.0.0.0 for external access
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
