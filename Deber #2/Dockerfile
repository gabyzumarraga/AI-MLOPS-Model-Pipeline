FROM python:3.12.9-slim

WORKDIR /srv

COPY requirements-serving.lock .
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-serving.lock \
    && useradd --create-home appuser

COPY app ./app
COPY release/DS-Fraud-Detection-Deber_2/v1 ./release

ENV RELEASE_DIR=/srv/release
EXPOSE 8000
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
