from django.urls import path

from .views import AccountDashboardView, RegisterView, UserLoginView, UserLogoutView

app_name = "users"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path(
        "dashboard/",
        AccountDashboardView.as_view(),
        name="dashboard",
    ),
]
