from django.urls import path

from . import views

app_name = "streams"

urlpatterns = [
    path("", views.home, name="home"),
    path("streams/new/", views.create, name="create"),
    path("streams/mine/", views.dashboard, name="dashboard"),
    path("streams/<uuid:stream_id>/studio/", views.broadcast, name="broadcast"),
    path("streams/<uuid:stream_id>/start/", views.start_stream, name="start"),
    path("streams/<uuid:stream_id>/end/", views.end_stream, name="end"),
    path("watch/<uuid:stream_id>/", views.watch, name="watch"),
]
