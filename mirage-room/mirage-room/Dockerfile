FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 mirage \
    && mkdir -p /app/data && chown mirage /app/data
USER mirage
ENV MIRAGE_HOST=0.0.0.0 MIRAGE_IN_CONTAINER=1 MIRAGE_DATA_DIR=/app/data
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"
CMD ["mirage-room", "serve"]
