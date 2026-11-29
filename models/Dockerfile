FROM python:3.12-slim
RUN pip install --no-cache-dir requests google-auth google-cloud-storage
WORKDIR /app
COPY models.py worker.py claude_batch.py /app/
CMD ["python", "worker.py"]
