from django.urls import path, include

from . import views

app_name = 'auth'


urlpatterns = [    path('connexion/' , views.connexion , name = 'connexion'),
    path('deconnexion/' , views.deconnexion , name = 'deconnexion'),        ]