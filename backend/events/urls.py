from django.urls import path
from .views import event_list, event_api

urlpatterns = [
    path("", event_list, name="event_list"),
    path("api/", event_api, name="event_api"),
]
