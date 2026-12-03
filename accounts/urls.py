from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.csrf_token, name="csrf_token"),

    path("register/", views.register, name="register"),

    path("login/", views.user_login, name="user_login"),

    path("save-profile/", views.save_profile, name="save_profile"),

    path("me/", views.current_user, name="current_user"),
]