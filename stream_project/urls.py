"""Project URLs — delegates everything to the apps."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("streams.urls")),  # home, broadcast, watch live here
]
