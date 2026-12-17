from django.urls import path

from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("disque/", views.disque, name="disque"),
    path("cle/", views.cle, name="cle"),
    path("application/", views.application, name="application"),
    path("performances/", views.performances, name="performances"),
]
