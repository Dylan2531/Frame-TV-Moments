FROM python:3.13-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir --only-binary=:all: Pillow==13.0.0 pillow-heif==1.9.0
COPY --chmod=644 local_net.py run_local.py art_protocol.py frame_tv.py storage.py icloud.py gphotos.py gallery.py designs.py sessions.py server.py index.html login.html app.webmanifest sw.js icon-192.png icon-512.png ./
USER 1000:1000
ENV HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Amsterdam
CMD ["python","-I","-S","run_local.py"]
# Testen tijdens de bouw / Build-time checks
RUN python -c "import pillow_heif"
COPY --chmod=644 test_network.py test_gallery.py ./
RUN python -B test_gallery.py && python -I -S test_network.py
HEALTHCHECK --interval=10s --start-period=10s --timeout=5s --retries=3 CMD ["python","-I","-S","-c","import http.client; c=http.client.HTTPConnection('127.0.0.1',8080,timeout=3); c.request('GET','/health'); raise SystemExit(c.getresponse().status!=200)"]
