FROM python:3.11-slim
WORKDIR /srv
COPY requirements-serving.lock .
RUN pip install --no-cache-dir -r requirements-serving.lock && useradd --create-home appuser
COPY app app
COPY release release
USER appuser
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
