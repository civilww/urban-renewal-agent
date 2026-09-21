FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --retries 5 --timeout 180 ".[a2a]"

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "urban_renewal_agent.agent.api.main:create_agent_app", "--factory", "--host", "0.0.0.0", "--port", "8001"]
