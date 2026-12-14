FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

COPY monitor.py .

COPY services.yaml .

COPY storage.py .

CMD ["python", "monitor.py"]