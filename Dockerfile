FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_DEBUG=0 BOOKSHOP_DATABASE=/data/db.sqlite
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home bookshop && mkdir /data && chown bookshop:bookshop /data
COPY app.py models.py validation.py schema.sql ./
COPY routes routes
COPY templates templates
COPY static static
RUN mkdir instance && chown bookshop:bookshop instance
USER bookshop
EXPOSE 8000
CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--call", "app:create_app"]
