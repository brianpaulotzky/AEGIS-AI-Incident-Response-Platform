FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api.py engine.py dashboard.py web.html ./
COPY data ./data

COPY inference ./inference
