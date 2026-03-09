from django.db import models

# Create your models here.
from django.contrib.auth.models import User 

from django.core.validators import MinValueValidator , MaxValueValidator

from django.db.models import Avg


class Filiere(models.Model):
    code = models.CharField(max_length = 10 , unique = True)
    nom = models.CharField(max_length = 100)
    responsable = models.ForeignKey(User , on_delete = models.SET_NULL , null = True , related_name="filiere_dirigees")
    actif = models.BooleanField(default = True)


    class Meta:
        verbose_name = "Filière"
        verbose_name_plural = "Filières"

    def __str__(self):
        return f'{self.code} -- {self.nom}'
    



class Etudiant(models.Model):
    ANNEES = [(i , f"{i}ème année") for i in range(1 , 6)]


    nom = models.CharField(max_length = 100)
    prenom = models.CharField(max_length = 100)
    email = models.EmailField(unique = True)
    matricule = models.CharField(max_length = 20 , unique = True)
    date_naissance = models.DateField(null=True , blank = True)
    photo = models.ImageField(upload_to = 'photos/' , null = True , blank = True)
    filiere = models.ForeignKey(Filiere , on_delete = models.SET_NULL , null = True , related_name="etudiants")
    annee = models.IntegerField(choices = ANNEES , validators=[MinValueValidator(1) , MaxValueValidator(5)])
    actif = models.BooleanField(default = True)
    date_inscription = models.DateField(auto_now_add = True)
    date_modification = models.DateField(auto_now = True)



    class Meta:
        verbose_name = "Etudiant"
        verbose_name_plural = "Etudiants"
        ordering = ['nom' , 'prenom']
        indexes = [
            models.Index(fields = ['nom' , 'prenom']),
            models.Index(fields = ['filiere' , 'annee']),
        ]

    def __str__(self):
        return f'{self.prenom} {self.nom} ({self.matricule})'
    
    @property
    def nom_complet(self):
        return f'{self.prenom} {self.nom}'
    

    @property
    def moyenne(self):
        result = self.notes.aggregate(moyenne = Avg('valeur'))
        return round(result["moyenne"] or 0.0 , 2) 
    

    @property
    def est_admis(self):
        return self.moyenne >= 10.0


class Note(models.Model):
    etudiant = models.ForeignKey(Etudiant , on_delete = models.CASCADE , related_name="notes")
    matiere = models.CharField(max_length = 100)
    valeur = models.FloatField(validators=[MinValueValidator(0.0) , MaxValueValidator(20.0)])
    date= models.DateField(auto_now_add = True)
    semestre = models.CharField(max_length = 20 , null = True , blank = True , default='S1')




    class Meta:

        ordering = ['-date' ,'matiere']
        unique_together = [['etudiant' , 'matiere' , 'semestre']]


    def __str__(self):
        return f'{self.matiere} : {self.valeur} ({self.semestre})'