FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/var/lib/urban-renewal-agent/huggingface

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --retries 5 --timeout 180 --upgrade pip
RUN pip install --no-cache-dir --retries 5 --timeout 180 --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple torch==2.6.0
RUN pip install --no-cache-dir --retries 5 --timeout 180 ".[embeddings]"

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "urban_renewal_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
