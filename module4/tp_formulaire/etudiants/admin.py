from django.contrib import admin
from .models import Filiere, Etudiant, Note


@admin.register(Filiere)
class FiliereAdmin(admin.ModelAdmin):
    list_display = ('code', 'nom', 'responsable', 'actif')
    search_fields = ('code', 'nom')
    list_filter = ('actif',)


@admin.register(Etudiant)
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ('matricule', 'nom', 'prenom', 'email', 'filiere', 'annee', 'actif')
    search_fields = ('matricule', 'nom', 'prenom', 'email')
    list_filter = ('filiere', 'annee', 'actif')
    date_hierarchy = 'date_inscription'


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('etudiant', 'matiere', 'valeur', 'date', 'semestre')
    search_fields = ('etudiant__nom', 'etudiant__prenom', 'matiere')
    list_filter = ('semestre', 'date')
