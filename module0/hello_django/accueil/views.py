# from django.shortcuts import render

# Create your views here.

from django.http import HttpResponse


def acceuil(req):
    return HttpResponse("<h1>Bonjour depuis django</h1> ")


def saluer(request , nom):
    return HttpResponse(f"<h1>Bonjour {nom} depuis django</h1>")
