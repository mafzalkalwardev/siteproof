FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
WORKDIR /app/backend
COPY backend/requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
RUN useradd --create-home --uid 10001 siteproof
COPY backend/ ./
COPY fixtures/ /app/fixtures/
USER siteproof
CMD ["python", "-m", "uvicorn", "siteproof.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
