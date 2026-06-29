# ============================================================
# Data Analysis Agent — Docker Image
# Base: Python 3.12.3 (exact version used in development)
# ============================================================
FROM python:3.12.3-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (leverages Docker layer cache)
COPY data_agent/requirements.txt ./requirements.txt

# Install Python dependencies — no proxy, no cache
RUN pip install --no-cache-dir -r requirements.txt

# Patch langgraph site-packages to fix version mismatch between
# langgraph 1.0.10 and langgraph-prebuilt 1.0.10 (Runtime attribute gaps)
# Using a standalone script avoids SyntaxErrors from embedding multi-line
# if-blocks inside a single-line shell -c string.
COPY patch_langgraph.py ./patch_langgraph.py
RUN python patch_langgraph.py && rm patch_langgraph.py

# ---------------------------------------------------------------
# Copy application source
# assets/ contains bq_client.py (imported by data_agent/agent/tools/bigquery.py)
# ---------------------------------------------------------------
COPY assets/ ./assets/
COPY data_agent/ ./data_agent/

# Set PYTHONPATH so both 'agent' package and 'assets' package are importable
ENV PYTHONPATH=/app/data_agent:/app



# Default Ollama endpoint — overridden by Docker Compose to point at the ollama service
# ChatOllama native API uses the root endpoint (no /v1 suffix)
ENV OLLAMA_HOST=http://ollama:11434
ENV OLLAMA_MODEL=llama3.1

WORKDIR /app/data_agent

# Health-check: ensure Python can import the agent package
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "from agent.graph import build_graph; print('ok')" || exit 1

CMD ["python", "main.py"]
