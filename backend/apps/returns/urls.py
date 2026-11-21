from django.urls import path
from . import views

urlpatterns = [
    path("returns", views.ReturnListCreateView.as_view(), name="returns-list-create"),
]
