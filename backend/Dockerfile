# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY ./app /app/app
COPY ./requirements.txt /app/requirements.txt
RUN pip install --upgrade pip
RUN pip install -r /app/requirements.txt

# Pre-download embedding and necessary model caches if desired (optional)
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
