from django.urls import path
from . import views

urlpatterns = [
    path("auth/register", views.AuthRegisterView.as_view(), name="auth-register"),
    path("auth/login", views.AuthLoginView.as_view(), name="auth-login"),
    path("auth/profile", views.AuthProfileView.as_view(), name="auth-profile"),
    path("auth/users", views.UserListView.as_view(), name="auth-users"),
]
