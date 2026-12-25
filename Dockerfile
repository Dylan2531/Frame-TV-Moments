FROM python:3.13-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir --only-binary=:all: Pillow==13.0.0 pillow-heif==1.9.0
COPY icloud.py gallery.py server.py index.html ./
USER 1000:1000
ENV HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Amsterdam
CMD ["python","server.py"]
