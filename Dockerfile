FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY server.py .
COPY tools/ ./tools/

EXPOSE 8080

CMD ["python", "server.py"]
