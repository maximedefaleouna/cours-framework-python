from django.shortcuts import render , get_list_or_404 , redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Etudiant, Filiere
from .forms import EtudiantForm



@login_required
def liste_etudiants(request):

    filiere = request.GET.get('filiere' , '')
    recherche = request.GET.get('q' , '')
    etudiants = Etudiant.objects.filter(actif = True)

    if filiere:
        etudiants = etudiants.filter(filiere__code = filiere)

    if recherche:
        etudiants = etudiants.filter(
            Q(nom__icontains = recherche) |
            Q(prenom__icontains = recherche) |
            Q(matricule__icontains = recherche)
        )

    etudiants = etudiants.order_by('nom' , 'prenom')
    paginator = Paginator(etudiants , 20)

    page_number = request.GET.get('page') or 1
    page = paginator.get_page(page_number)

    return render(request , 'etudiants/liste.html' , {
        'etudiants': page,  
        'filiere': filiere,
        'recherche': recherche,
        'total': etudiants.count(),
        'filieres': Filiere.objects.filter(actif=True)
    })




@login_required
def formulaire_etudiant(request , pk = None):

    etudiant = get_list_or_404(Etudiant , pk = pk) if pk else None

    if request.method == 'POST':

        form = EtudiantForm(request.POST , instance = etudiant)

        if form.is_valid():
            etu = form.save()
            messages.success(request , f"Etudiant {etu.prenom} {etu.nom} enregistré avec succès")
            return redirect('etudiants:detail' , pk = etu.pk)
        
        else:
            form = EtudiantForm(instance = etudiant)

        return render(request , 'etudiants/formulaire.html' , {
            'form': form,   
            'titre':'Modifier' if pk else 'creer',
            'etudiant': etudiant
        })
    else:
        form = EtudiantForm(instance = etudiant)
        return render(request , 'etudiants/formulaire.html' , {
            'form': form,   
            'titre':'Modifier' if pk else 'créer',
            'etudiant': etudiant
        })


@login_required
def detail_etudiant(request , pk):
    etudiant = get_list_or_404(Etudiant , pk = pk)
    return render(request , 'etudiants/detail.html' , {'etudiant': etudiant})


@login_required
def supprimer_etudiant(request , pk):
    etudiant = get_list_or_404(Etudiant , pk = pk)
    
    if request.method == 'POST':
        etudiant.delete()
        messages.success(request , f"L'étudiant {etudiant.prenom} {etudiant.nom} a été supprimé avec succès")
        return redirect('etudiants:liste')
    
    return render(request , 'etudiants/confirmation_suppression.html' , {'etudiant': etudiant})