from django import forms
from django.core.exceptions import ValidationError

from  .models import Etudiant , Filiere



class EtudiantForm(forms.ModelForm):

    class Meta:
        model = Etudiant
        fields = ['nom' , 'prenom' , 'email' , 'matricule' , 'date_naissance' , 'photo' , 'filiere' , 'annee' ,'actif']


    widgets = {
        'nom': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Dupont'}),
        'prenom': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Jean'}),
        'date_naissance': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),  
        'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'jean.dupont@example.com'}),
        'matricule': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: ETU2024001'}),
        'photo': forms.FileInput(attrs={'class': 'form-control'}),
        'filiere': forms.Select(attrs={'class': 'form-select'}),
        'annee': forms.Select(attrs={'class': 'form-select'}),
        'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    }


    def clean_email(self):
        email = self.cleaned_data['email']
        if Etudiant.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Cet email est déjà utilisé par un autre étudiant.")
        return email
    
    def clean_matricule(self):
        matricule = self.cleaned_data['matricule']
        if Etudiant.objects.filter(matricule=matricule).exclude(pk=self.instance.pk).exists():
            raise ValidationError("Ce matricule est déjà utilisé par un autre étudiant.")
        return matricule
    
    def clean(self):
        cleaned = super().clean()
        filiere = cleaned.get('filiere')
        annee = cleaned.get('annee')


        if filiere and annee:
            if filiere.code.startswith('M') and annee < 4:
                raise ValidationError("Les étudiants en filière CS ne peuvent pas être en année supérieure à 4.")
            
        return cleaned

