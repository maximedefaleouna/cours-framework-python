from urllib import request

from django.shortcuts import render , redirect
from django.contrib.auth.decorators import login_required , permission_required
from django.contrib import messages
from django.contrib.auth import authenticate , login , logout
from django.contrib.auth.forms import AuthenticationForm 
# Create your views here.




def connexion(request):
    if request.user.is_authenticated:
        return redirect('etudiants:liste')
    
    if request.method == 'POST':

        form = AuthenticationForm(request , data = request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request , user)
            messages.success(request , f"Bienvenue {user.first_name} {user.last_name}")

            next_url = request.GET.get('next') or 'etudiants:liste'
            return redirect(next_url)
          
        
        else:
            messages.error(request , "Nom d'utilisateur ou mot de passe incorrect")
    else:
        form = AuthenticationForm()

    return render(request , 'auth/connexion.html' , {'form': form})




def deconnexion(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request , "Vous avez été déconnecté")
        return redirect('auth:connexion')
    



@permission_required('etudiants.delete_etudiant' , raise_exception=True)
def supprimer_admin(request , pk):
    pass