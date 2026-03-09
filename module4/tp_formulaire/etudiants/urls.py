from django.urls import path
from . import views



app_name = 'etudiants'

urlpatterns = [
    path('' , views.liste_etudiants , name = 'liste'),
    path('<int:pk>/' , views.detail_etudiant , name = 'detail'),
    path('<int:pk>/modifier/' , views.formulaire_etudiant , name = 'modifier'),
    path('nouveau/' , views.formulaire_etudiant , name = 'creer'),
    path('<int:pk>/supprimer/' , views.supprimer_etudiant , name = 'supprimer'),
]