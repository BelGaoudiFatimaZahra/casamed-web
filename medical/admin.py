from django.contrib import admin
from .models import Medecin, Patient, RendezVous


@admin.register(Medecin)
class MedecinAdmin(admin.ModelAdmin):
    list_display  = ['nom', 'prenom', 'specialite', 'note', 'ville', 'actif', 'photo_url', 'description']
    list_filter   = ['specialite', 'actif', 'ville']
    search_fields = ['nom', 'prenom']
    list_editable = ['actif']


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display  = ['nom', 'prenom', 'email', 'tel', 'ville']
    search_fields = ['nom', 'prenom', 'email']


@admin.register(RendezVous)
class RendezVousAdmin(admin.ModelAdmin):
    list_display  = ['patient', 'medecin', 'date', 'heure', 'statut', 'paiement', 'montant']
    list_filter   = ['statut', 'paiement']
    search_fields = ['patient__nom', 'medecin__nom']
    list_editable = ['statut', 'paiement']
