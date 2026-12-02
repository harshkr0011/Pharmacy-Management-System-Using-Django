from pathlib import Path
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

BASE_DIR = Path(__file__).resolve().parent.parent
CLIENT_DIST_DIR = BASE_DIR.parent / "client" / "dist"


def home(_request):
    return JsonResponse(
        {
            "success": True,
            "system": "PharmaCare Pharmacy Management System API",
            "status": "online",
            "version": "1.0.0",
            "admin_panel": "/admin/",
            "endpoints": {
                "auth": "/api/auth/login",
                "categories": "/api/categories",
                "medicines": "/api/medicines",
                "inventory": "/api/inventory/batches",
                "sales": "/api/sales",
                "purchases": "/api/purchases",
                "suppliers": "/api/suppliers",
                "reports": "/api/reports/dashboard",
            },
        },
        status=200,
    )


def serve_react_app(request):
    index_file = CLIENT_DIST_DIR / "index.html"
    if index_file.exists():
        with open(index_file, "r", encoding="utf-8") as f:
            return HttpResponse(f.read(), content_type="text/html")
    return home(request)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api", home),
    path("api/", home),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.catalog.urls")),
    path("api/", include("apps.suppliers.urls")),
    path("api/", include("apps.inventory.urls")),
    path("api/", include("apps.purchases.urls")),
    path("api/", include("apps.sales.urls")),
    path("api/", include("apps.returns.urls")),
    path("api/", include("apps.auditing.urls")),
    path("api/", include("apps.reports.urls")),
    path("api/", include("apps.assistant.urls")),
    # Serve client static assets (js, css, images) compiled by Vite
    re_path(r"^assets/(?P<path>.*)$", serve, {"document_root": str(CLIENT_DIST_DIR / "assets")}),
    # Catch-all: Route any non-API and non-admin URL to the React SPA index.html
    re_path(r"^(?!api/|admin/).*$", serve_react_app),
]
