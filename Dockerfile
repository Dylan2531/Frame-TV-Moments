FROM python:3.13-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir --only-binary=:all: Pillow==13.0.0 pillow-heif==1.9.0
COPY icloud.py gallery.py server.py index.html ./
USER 1000:1000
ENV HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Amsterdam
CMD ["python","server.py"]
# Testen tijdens de bouw / Build-time checks
RUN python -c "import pillow_heif"
COPY test_gallery.py ./
RUN python -B test_gallery.py
HEALTHCHECK --interval=10s --start-period=10s --timeout=5s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=3)"]
