FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

# PEFT and Transformers are installed for the Policy service only.  They remain
# inert until the explicit local_peft provider receives a real task.
RUN pip install --no-cache-dir --retries 5 --timeout 180 ".[a2a,training]"

EXPOSE 8011

CMD ["python", "-m", "uvicorn", "urban_renewal_agent.multi_agent.api:create_policy_app", "--factory", "--host", "0.0.0.0", "--port", "8011"]
