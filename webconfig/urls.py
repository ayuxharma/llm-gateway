from django.contrib import admin
from django.urls import path

from playground.views import home, usage_dashboard

urlpatterns = [
    path("", home, name="playground"),
    path("usage/", usage_dashboard, name="usage"),
    path("admin/", admin.site.urls),
]