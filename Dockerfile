# Two small images from one file: the MCP server and the app.
FROM python:3.11-slim AS mcp
WORKDIR /srv
COPY mcp_server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY mcp_server mcp_server
RUN useradd helpdesk
USER helpdesk
CMD ["python", "-m", "mcp_server.server"]

FROM python:3.11-slim AS app
WORKDIR /srv
ENV MODEL_DIR=/models HF_HUB_DISABLE_TELEMETRY=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# The search and speech models are downloaded while building, so starting up needs no download.
COPY scripts/get_models.py scripts/get_models.py
RUN python scripts/get_models.py && chmod -R a+rwX /models
ENV HF_HUB_OFFLINE=1
COPY app app
COPY mcp_server mcp_server
COPY policies policies
COPY web web
COPY tests tests
COPY scripts scripts
RUN useradd helpdesk
USER helpdesk
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8030"]
