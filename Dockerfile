# Dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# runtime deps
RUN pip install --no-cache-dir uvicorn clearml-mcp

# (optional) also install fastmcp so type checks succeed regardless of which is used
RUN pip install --no-cache-dir fastmcp

WORKDIR /app
COPY entrypoint.py /app/entrypoint.py

EXPOSE 8000
CMD ["python", "/app/entrypoint.py"]
