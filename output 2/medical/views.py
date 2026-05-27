import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required, user_passes_test

from .models import Medecin, Patient, RendezVous
from .forms import LoginForm, RegisterForm, RendezVousForm


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_patient(user):
    """Retourne le Patient lié à l'utilisateur Django, ou None."""
    try:
        return Patient.objects.get(email=user.email)
    except Patient.DoesNotExist:
        return None

def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────
# PORTAIL (page d'accueil)
# ─────────────────────────────────────────────

def portal(request):
    return render(request, 'medical/portal.html')


# ─────────────────────────────────────────────
# AUTHENTIFICATION CLIENT
# ─────────────────────────────────────────────

def client_login(request):
    """Page login/register patient."""
    if request.user.is_authenticated and not request.user.is_staff:
        return redirect('client_dashboard')

    login_form    = LoginForm()
    register_form = RegisterForm()
    active_tab    = 'login'

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'login':
            login_form = LoginForm(request.POST)
            if login_form.is_valid():
                email    = login_form.cleaned_data['email']
                password = login_form.cleaned_data['password']
                user     = authenticate(request, username=email, password=password)
                if user and not user.is_staff:
                    login(request, user)
                    return redirect('client_dashboard')
                messages.error(request, 'Email ou mot de passe incorrect.')
            active_tab = 'login'

        elif action == 'register':
            register_form = RegisterForm(request.POST)
            if register_form.is_valid():
                data = register_form.cleaned_data
                # Créer l'utilisateur Django
                if User.objects.filter(username=data['email']).exists():
                    messages.error(request, 'Cet email est déjà utilisé.')
                else:
                    user = User.objects.create_user(
                        username=data['email'],
                        email=data['email'],
                        password=data['password'],
                        first_name=data['prenom'],
                        last_name=data['nom'],
                    )
                    # Créer le Patient lié
                    Patient.objects.create(
                        nom=data['nom'],
                        prenom=data['prenom'],
                        email=data['email'],
                        tel=data['tel'],
                        ville=data['ville'],
                    )
                    login(request, user)
                    messages.success(request, f"Bienvenue {data['prenom']} !")
                    return redirect('client_dashboard')
            active_tab = 'register'

    return render(request, 'medical/client_login.html', {
        'login_form':    login_form,
        'register_form': register_form,
        'active_tab':    active_tab,
    })


def client_logout(request):
    logout(request)
    return redirect('portal')


# ─────────────────────────────────────────────
# ESPACE CLIENT
# ─────────────────────────────────────────────

@login_required(login_url='client_login')
def client_dashboard(request):
    patient = get_patient(request.user)
    if not patient:
        messages.error(request, "Profil patient introuvable.")
        return redirect('client_login')

    medecins    = list(Medecin.objects.filter(actif=True).values(
        'id', 'nom', 'prenom', 'specialite', 'note', 'latitude', 'longitude', 'ville'
    ))
    specialites = Medecin.objects.filter(actif=True).values_list('specialite', flat=True).distinct()
    mes_rdvs    = RendezVous.objects.filter(patient=patient).select_related('medecin')[:10]

    return render(request, 'medical/client_dashboard.html', {
        'patient':    patient,
        'medecins':   json.dumps(medecins),
        'specialites': specialites,
        'mes_rdvs':   mes_rdvs,
    })


@login_required(login_url='client_login')
@require_POST
def prendre_rdv(request):
    """API endpoint : le client prend un RDV."""
    patient = get_patient(request.user)
    if not patient:
        return JsonResponse({'error': 'Profil introuvable'}, status=400)

    data     = json.loads(request.body)
    medecin  = get_object_or_404(Medecin, pk=data['medecin_id'])

    # Vérifie doublon
    if RendezVous.objects.filter(medecin=medecin, date=data['date'], heure=data['heure']).exclude(statut='annule').exists():
        return JsonResponse({'error': 'Ce créneau est déjà pris.'}, status=409)

    rdv = RendezVous.objects.create(
        patient=patient,
        medecin=medecin,
        date=data['date'],
        heure=data['heure'],
        montant=data.get('montant', 300),
    )
    return JsonResponse({'success': True, 'rdv_id': rdv.id})


@login_required(login_url='client_login')
@require_POST
def annuler_rdv(request, rdv_id):
    patient = get_patient(request.user)
    rdv     = get_object_or_404(RendezVous, pk=rdv_id, patient=patient)
    rdv.statut = 'annule'
    rdv.save()
    return JsonResponse({'success': True})


@login_required(login_url='client_login')
@require_POST
def laisser_avis(request, rdv_id):
    patient = get_patient(request.user)
    rdv     = get_object_or_404(RendezVous, pk=rdv_id, patient=patient, statut='termine')
    data    = json.loads(request.body)
    rdv.note        = data.get('note', 3)
    rdv.commentaire = data.get('commentaire', '')
    rdv.avis_laisse = True
    rdv.save()
    # Met à jour la note moyenne du médecin
    from django.db.models import Avg
    avg = RendezVous.objects.filter(medecin=rdv.medecin, avis_laisse=True).aggregate(Avg('note'))['note__avg']
    rdv.medecin.note = round(avg)
    rdv.medecin.save()
    return JsonResponse({'success': True})


# ─────────────────────────────────────────────
# AUTHENTIFICATION ADMIN
# ─────────────────────────────────────────────

def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_dashboard')

    if request.method == 'POST':
        email    = request.POST.get('email')
        password = request.POST.get('password')
        user     = authenticate(request, username=email, password=password)
        if user and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')
        messages.error(request, 'Identifiants administrateur incorrects.')

    return render(request, 'medical/admin_login.html')


def admin_logout(request):
    logout(request)
    return redirect('portal')


# ─────────────────────────────────────────────
# DASHBOARD ADMIN
# ─────────────────────────────────────────────

@user_passes_test(is_admin, login_url='admin_login')
def admin_dashboard(request):
    stats = {
        'total_medecins':  Medecin.objects.filter(actif=True).count(),
        'total_patients':  Patient.objects.count(),
        'total_rdv':       RendezVous.objects.count(),
        'rdv_en_attente':  RendezVous.objects.filter(statut='en_attente').count(),
        'rdv_confirmes':   RendezVous.objects.filter(statut='confirme').count(),
        'rdv_termines':    RendezVous.objects.filter(statut='termine').count(),
        'recettes_totales': sum(
            r.montant for r in RendezVous.objects.filter(paiement='paye')
        ),
    }
    derniers_rdv = RendezVous.objects.select_related('patient', 'medecin').order_by('-created_at')[:20]
    medecins     = Medecin.objects.filter(actif=True)

    return render(request, 'medical/admin_dashboard.html', {
        'stats':       stats,
        'derniers_rdv': derniers_rdv,
        'medecins':    medecins,
    })


# ─── API JSON pour l'admin ───

@user_passes_test(is_admin, login_url='admin_login')
def api_medecins(request):
    """GET: liste | POST: créer"""
    if request.method == 'GET':
        data = list(Medecin.objects.filter(actif=True).values())
        return JsonResponse(data, safe=False)

    if request.method == 'POST':
        d = json.loads(request.body)
        m = Medecin.objects.create(
            nom=d['nom'], prenom=d['prenom'],
            specialite=d['specialite'], note=d.get('note', 3),
            latitude=d['latitude'], longitude=d['longitude'],
            ville=d.get('ville', 'Casablanca'),
        )
        return JsonResponse({'success': True, 'id': m.id})


@user_passes_test(is_admin, login_url='admin_login')
def api_medecin_detail(request, medecin_id):
    """PUT: modifier | DELETE: désactiver"""
    medecin = get_object_or_404(Medecin, pk=medecin_id)

    if request.method == 'PUT':
        d = json.loads(request.body)
        for field in ['nom', 'prenom', 'specialite', 'note', 'latitude', 'longitude', 'ville']:
            if field in d:
                setattr(medecin, field, d[field])
        medecin.save()
        return JsonResponse({'success': True})

    if request.method == 'DELETE':
        medecin.actif = False
        medecin.save()
        return JsonResponse({'success': True})


@user_passes_test(is_admin, login_url='admin_login')
def api_rdv_list(request):
    rdvs = RendezVous.objects.select_related('patient', 'medecin').order_by('-date', '-heure')
    data = [{
        'id':            r.id,
        'patient':       r.patient.nom_complet,
        'medecin':       r.medecin.nom_complet,
        'specialite':    r.medecin.specialite,
        'date':          str(r.date),
        'heure':         str(r.heure),
        'statut':        r.statut,
        'paiement':      r.paiement,
        'montant':       r.montant,
    } for r in rdvs]
    return JsonResponse(data, safe=False)


@user_passes_test(is_admin, login_url='admin_login')
@require_POST
def api_rdv_statut(request, rdv_id):
    rdv    = get_object_or_404(RendezVous, pk=rdv_id)
    d      = json.loads(request.body)
    statut = d.get('statut')
    if statut in dict(RendezVous.STATUT_CHOICES):
        rdv.statut = statut
        rdv.save()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Statut invalide'}, status=400)
