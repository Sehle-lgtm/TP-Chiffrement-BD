from django.urls import include, path

urlpatterns = [
    path("", include("chiffrement.urls")),
]
