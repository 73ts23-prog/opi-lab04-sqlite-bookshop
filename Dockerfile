FROM python:3.14-slim AS dependencies
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.14-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_DEBUG=0 BOOKSHOP_DATABASE=/data/db.sqlite BOOKSHOP_SECRET_FILE=/data/secret.key
ENV PATH="/opt/venv/bin:${PATH}"
WORKDIR /app
COPY --from=dependencies /opt/venv /opt/venv
RUN useradd --create-home bookshop && mkdir /data && chown bookshop:bookshop /data
COPY app.py models.py validation.py schema.sql API.md ./
COPY routes routes
COPY templates templates
COPY static static
RUN mkdir instance && chown bookshop:bookshop instance
USER bookshop
EXPOSE 8000
CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--call", "app:create_app"]
