FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY observability.py graph_intel.py investigator.py api.py engine.py security.py bootstrap.py dashboard.py web.html ./
COPY data ./data

COPY inference ./inference
COPY streaming ./streaming
COPY requirements-streaming.txt .
RUN pip install --no-cache-dir -r requirements-streaming.txt
RUN groupadd -g 10001 aegis && useradd -u 10001 -g aegis -m aegis && mkdir -p /state && chown -R aegis:aegis /state
USER 10001:10001
