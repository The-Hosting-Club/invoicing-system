FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.109.0 uvicorn jinja2==3.1.3 httpx python-multipart
COPY . .
EXPOSE 8000
CMD uvicorn app:app --host 0.0.0.0 --port 8000
