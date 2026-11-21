"""
PharmaCare Production Server Runner
Runs a multi-threaded production WSGI server (Waitress) serving:
- React Single Page Application (SPA)
- Django REST Framework (DRF) APIs
- Django Administration Panel
"""
import os
import sys
from pathlib import Path

# Setup paths and environment
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pharmacare.settings")

import django
django.setup()

from pharmacare.wsgi import application
from waitress import serve

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")
    threads = int(os.environ.get("THREADS", 8))

    print("=" * 65)
    print("  PHARMACARE PRODUCTION APPLICATION SERVER (Waitress WSGI)")
    print("=" * 65)
    print(f"  * Status: LIVE & SERVING")
    print(f"  * Local URL:       http://127.0.0.1:{port}")
    print(f"  * Network URL:     http://{host}:{port}")
    print(f"  * React Web App:   http://127.0.0.1:{port}/")
    print(f"  * REST API Index:  http://127.0.0.1:{port}/api/")
    print(f"  * Django Admin:    http://127.0.0.1:{port}/admin/")
    print(f"  * Concurrency:     {threads} worker threads")
    print("=" * 65)
    print("  Press Ctrl+C to stop the server.\n")

    serve(application, host=host, port=port, threads=threads)
