import json
from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q, Sum, Avg
from django.db.models.functions import Coalesce
from django.contrib.auth.hashers import make_password, check_password

from .models import Medecin, Patient, RendezVous, Utilisateur
from .forms import LoginForm, RegisterForm, RendezVousForm


# ─────────────────────────────────────────────
# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
# AUTH CLIENT BASEE SUR LA TABLE `utilisateur`
# ─────────────────────────────────────────────

def get_current_utilisateur(request):
    """Retourne l'Utilisateur connecté (depuis la session) ou None."""
    uid = request.session.get('utilisateur_id')
    if not uid:
        return None
    try:
        return Utilisateur.objects.get(pk=uid)
    except Utilisateur.DoesNotExist:
        return None


def utilisateur_login_required(view_func):
    """Décorateur : redirige vers client_login si pas connecté via Utilisateur."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.session.get('utilisateur_id'):
            return redirect('client_login')
        return view_func(request, *args, **kwargs)
    return _wrapped


# ─────────────────────────────────────────────
# AUTH MEDECIN (espace medecin)
# ─────────────────────────────────────────────

def get_current_medecin(request):
    """Retourne le Medecin connecte (session) ou None."""
    mid = request.session.get('medecin_id')
    if not mid:
        return None
    try:
        return Medecin.objects.get(pk=mid)
    except Medecin.DoesNotExist:
        return None


def medecin_login_required(view_func):
    """Décorateur : redirige vers doctor_login si pas connecté en tant que Medecin."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.session.get('medecin_id'):
            return redirect('doctor_login')
        return view_func(request, *args, **kwargs)
    return _wrapped


MEDECIN_CITY = 'Casablanca'
CASABLANCA_CENTER = (33.5731, -7.5898)
CASABLANCA_BOUNDS = {
    'lat_min': 33.45,
    'lat_max': 33.68,
    'lng_min': -7.75,
    'lng_max': -7.48,
}


def normalize_casablanca_coordinates(latitude, longitude):
    """Ramene les coordonnees hors Casablanca vers un point par defaut a Casa."""
    if (
        CASABLANCA_BOUNDS['lat_min'] <= latitude <= CASABLANCA_BOUNDS['lat_max']
        and CASABLANCA_BOUNDS['lng_min'] <= longitude <= CASABLANCA_BOUNDS['lng_max']
    ):
        return latitude, longitude
    return CASABLANCA_CENTER


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_patient(utilisateur):
    """Retourne le Patient lié à l'Utilisateur (via email), ou None."""
    if not utilisateur:
        return None
    try:
        return Patient.objects.get(email=utilisateur.email)
    except Patient.DoesNotExist:
        return None

def is_admin(user):
    return user.is_authenticated and user.is_staff


# ─────────────────────────────────────────────
# PORTAIL (page d'accueil)
# ─────────────────────────────────────────────

def portal(request):
    medecins = Medecin.objects.filter(actif=True, ville=MEDECIN_CITY).order_by('nom', 'prenom')
    rdvs = RendezVous.objects.none()

    utilisateur = get_current_utilisateur(request)
    if utilisateur:
        patient = get_patient(utilisateur)
        if patient:
            rdvs = RendezVous.objects.filter(patient=patient).select_related('medecin')

    return render(request, 'medical/portal.html', {
        'medecins': medecins,
        'rdvs': rdvs,
        'utilisateur': utilisateur,
    })


# ─────────────────────────────────────────────
# AUTHENTIFICATION CLIENT
# ─────────────────────────────────────────────

def client_login(request):
    """Page login/register patient — utilise la table `utilisateur`."""
    # Si déjà connecté via la table utilisateur, on redirige
    if request.session.get('utilisateur_id'):
        return redirect('client_dashboard')

    login_form    = LoginForm()
    register_form = RegisterForm()
    active_tab    = 'login'

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'login':
            login_form = LoginForm(request.POST)
            if login_form.is_valid():
                email    = login_form.cleaned_data['email'].strip().lower()
                password = login_form.cleaned_data['password']
                # On cherche l'utilisateur dans la table `utilisateur`
                utilisateur = Utilisateur.objects.filter(email__iexact=email).first()
                # Verifie le mot de passe : hashe (Django) OU en clair (legacy)
                pwd_ok = False
                if utilisateur:
                    stored = utilisateur.motDePasse
                    # Si le mot de passe ressemble a un hash Django (commence par algo$)
                    if stored.startswith(('pbkdf2_', 'bcrypt', 'argon2', 'scrypt')):
                        pwd_ok = check_password(password, stored)
                    else:
                        # Legacy : compare en clair, puis migre vers hash
                        if stored == password:
                            pwd_ok = True
                            utilisateur.motDePasse = make_password(password)
                            utilisateur.save()
                if utilisateur and pwd_ok:
                    # Connexion : on stocke l'id dans la session
                    request.session['utilisateur_id'] = utilisateur.id
                    request.session['utilisateur_nom'] = utilisateur.nom_complet
                    # On s'assure qu'un Patient existe pour les RDVs
                    Patient.objects.get_or_create(
                        email=utilisateur.email,
                        defaults={
                            'nom': utilisateur.nom,
                            'prenom': utilisateur.prenom,
                            'tel': '',
                            'ville': 'Casablanca',
                        },
                    )
                    return redirect('client_dashboard')
                messages.error(request, 'Email ou mot de passe incorrect.')
            active_tab = 'login'

        elif action == 'register':
            register_form = RegisterForm(request.POST)
            if register_form.is_valid():
                data = register_form.cleaned_data
                email = data['email'].strip().lower()
                if Utilisateur.objects.filter(email__iexact=email).exists():
                    messages.error(request, 'Cet email est déjà utilisé.')
                    active_tab = 'register'
                else:
                    # Créer l'utilisateur dans la table `utilisateur` (mot de passe hashe)
                    utilisateur = Utilisateur.objects.create(
                        nom=data['nom'],
                        prenom=data['prenom'],
                        email=email,
                        motDePasse=make_password(data['password']),
                    )
                    # Créer aussi un Patient (lié par email) pour les RDVs
                    Patient.objects.get_or_create(
                        email=email,
                        defaults={
                            'nom': data['nom'],
                            'prenom': data['prenom'],
                            'tel': '',
                            'ville': 'Casablanca',
                        },
                    )
                    # Connexion automatique
                    request.session['utilisateur_id'] = utilisateur.id
                    request.session['utilisateur_nom'] = utilisateur.nom_complet
                    messages.success(request, f"Bienvenue {data['prenom']} !")
                    return redirect('client_dashboard')
            else:
                active_tab = 'register'

    return render(request, 'medical/client_login.html', {
        'login_form':    login_form,
        'register_form': register_form,
        'active_tab':    active_tab,
    })


def client_logout(request):
    # On vide nos clés de session liées au client (sans toucher à l'admin Django)
    for key in ('utilisateur_id', 'utilisateur_nom'):
        request.session.pop(key, None)
    return redirect('portal')


# ─────────────────────────────────────────────
# ESPACE CLIENT
# ─────────────────────────────────────────────

@utilisateur_login_required
def client_dashboard(request):
    utilisateur = get_current_utilisateur(request)
    if not utilisateur:
        return redirect('client_login')

    patient = get_patient(utilisateur)
    if not patient:
        # Créer le patient à la volée s'il n'existe pas (lié par email)
        try:
            patient = Patient.objects.create(
                nom=utilisateur.nom,
                prenom=utilisateur.prenom,
                email=utilisateur.email,
                tel='',
                ville='Casablanca',
            )
        except Exception:
            messages.error(request, "Erreur lors de la création du profil patient.")
            return redirect('client_login')

    # On affiche TOUS les medecins (sans filtre actif/ville pour eviter les listes vides)
    medecins_qs = Medecin.objects.all()
    medecins    = list(medecins_qs.values(
        'id', 'nom', 'prenom', 'specialite', 'photo_url', 'description', 'note',
        'latitude', 'longitude', 'ville', 'prix_consultation'
    ))
    specialites = medecins_qs.values_list('specialite', flat=True).distinct()
    mes_rdvs    = RendezVous.objects.filter(patient=patient).select_related('medecin')[:10]

    return render(request, 'medical/client_dashboard.html', {
        'patient':    patient,
        'utilisateur': utilisateur,
        # Pas de json.dumps ici : le template utilise |json_script qui s'en charge
        'medecins':   medecins,
        'specialites': specialites,
        'mes_rdvs':   mes_rdvs,
    })


@utilisateur_login_required
@require_POST
def prendre_rdv(request):
    """API endpoint : le client prend un RDV. Applique toutes les regles metier."""
    from datetime import datetime, date as date_cls

    utilisateur = get_current_utilisateur(request)
    patient = get_patient(utilisateur)
    if not patient:
        return JsonResponse({'error': 'Profil introuvable'}, status=400)

    data     = json.loads(request.body)
    medecin  = get_object_or_404(Medecin, pk=data['medecin_id'], actif=True, ville=MEDECIN_CITY)

    # Parsing robuste de la date / heure
    try:
        rdv_date  = datetime.strptime(data['date'], '%Y-%m-%d').date()
        # Heure peut etre "10:00" ou "10:00:00"
        heure_str = data['heure'][:5]
        rdv_heure = datetime.strptime(heure_str, '%H:%M').time()
        rdv_dt    = datetime.combine(rdv_date, rdv_heure)
    except (KeyError, ValueError):
        return JsonResponse({'error': 'Date ou heure invalide.'}, status=400)

    # REGLE 1 : refuser si la date est deja passee
    if rdv_dt < datetime.now():
        return JsonResponse({'error': "Ce creneau est deja passe, reservation impossible."}, status=400)

    # REGLE 2 : refuser si le jour est dans les jours indisponibles du medecin
    jours_indispo = medecin.get_jours_indisponibles() or []
    if data['date'] in jours_indispo:
        return JsonResponse({'error': "Le medecin n'est pas disponible ce jour-la."}, status=400)

    # REGLE 3 : un patient ne peut avoir qu'UN SEUL RDV actif par medecin
    if RendezVous.objects.filter(
        patient=patient, medecin=medecin
    ).exclude(statut__in=['annule', 'termine']).exists():
        return JsonResponse({
            'error': "Vous avez deja un rendez-vous actif avec ce medecin. Annulez-le ou attendez qu'il soit termine avant d'en reserver un autre."
        }, status=400)

    # REGLE 4 : le creneau ne doit pas etre deja pris (par n'importe quel patient)
    if RendezVous.objects.filter(
        medecin=medecin, date=rdv_date, heure=rdv_heure
    ).exclude(statut='annule').exists():
        return JsonResponse({'error': 'Ce creneau est deja pris par un autre patient.'}, status=409)

    # Le prix est fixe par le medecin, le patient NE PEUT PAS le modifier
    rdv = RendezVous.objects.create(
        patient=patient,
        medecin=medecin,
        date=rdv_date,
        heure=rdv_heure,
        montant=medecin.prix_consultation or 300,
    )
    return JsonResponse({'success': True, 'rdv_id': rdv.id})


@utilisateur_login_required
@require_POST
def annuler_rdv(request, rdv_id):
    utilisateur = get_current_utilisateur(request)
    patient = get_patient(utilisateur)
    if not patient:
        return JsonResponse({'error': 'Profil introuvable'}, status=400)

    rdv = get_object_or_404(RendezVous, pk=rdv_id, patient=patient)

    if rdv.statut == 'annule':
        return JsonResponse({'error': 'Ce rendez-vous est deja annule.'}, status=400)

    if rdv.statut == 'termine':
        return JsonResponse({'error': 'Un rendez-vous termine ne peut pas etre annule.'}, status=400)

    rdv.statut = 'annule'
    rdv.save()
    return JsonResponse({'success': True})


@utilisateur_login_required
@require_POST
def laisser_avis(request, rdv_id):
    utilisateur = get_current_utilisateur(request)
    patient = get_patient(utilisateur)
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
# ESPACE MEDECIN (login + dashboard prive)
# ─────────────────────────────────────────────

def doctor_login(request):
    """Page de connexion pour les medecins."""
    if request.session.get('medecin_id'):
        return redirect('doctor_dashboard')

    if request.method == 'POST':
        email    = (request.POST.get('email') or '').strip().lower()
        password = request.POST.get('password') or ''
        medecin = Medecin.objects.filter(email__iexact=email, actif=True).first()
        # Verification : hash Django OU clair (legacy, migre automatiquement)
        pwd_ok = False
        if medecin:
            stored = medecin.motDePasse
            if stored.startswith(('pbkdf2_', 'bcrypt', 'argon2', 'scrypt')):
                pwd_ok = check_password(password, stored)
            else:
                if stored == password:
                    pwd_ok = True
                    medecin.motDePasse = make_password(password)
                    medecin.save()
        if medecin and pwd_ok:
            request.session['medecin_id'] = medecin.id
            request.session['medecin_nom'] = f"Dr. {medecin.nom} {medecin.prenom}"
            return redirect('doctor_dashboard')
        messages.error(request, 'Email ou mot de passe incorrect.')

    return render(request, 'medical/doctor_login.html')


def doctor_logout(request):
    for key in ('medecin_id', 'medecin_nom'):
        request.session.pop(key, None)
    return redirect('doctor_login')


@medecin_login_required
def doctor_dashboard(request):
    medecin = get_current_medecin(request)
    if not medecin:
        return redirect('doctor_login')

    rendez_vous = (
        RendezVous.objects
        .filter(medecin=medecin)
        .select_related('patient')
        .order_by('-date', '-heure')
    )

    # Recettes totales = somme des montants des RDV termines OU payes
    recettes = sum(
        r.montant for r in rendez_vous
        if r.statut == 'termine' or r.paiement == 'paye'
    )

    stats = {
        'total_rdv':       rendez_vous.count(),
        'rdv_en_attente':  rendez_vous.filter(statut='en_attente').count(),
        'rdv_confirmes':   rendez_vous.filter(statut='confirme').count(),
        'rdv_termines':    rendez_vous.filter(statut='termine').count(),
        'rdv_annules':     rendez_vous.filter(statut='annule').count(),
        'recettes_totales': recettes,
        'patients_uniques': rendez_vous.values('patient_id').distinct().count(),
    }

    # ─── Donnees pour les graphiques ───
    # 1) RDV par statut (donut)
    chart_status = {
        'labels': ['En attente', 'Confirmes', 'Termines', 'Annules'],
        'data':   [stats['rdv_en_attente'], stats['rdv_confirmes'], stats['rdv_termines'], stats['rdv_annules']],
    }

    # 2) RDV par mois (6 derniers mois)
    from collections import OrderedDict
    from datetime import date
    mois_labels_fr = ['Jan', 'Fev', 'Mar', 'Avr', 'Mai', 'Jun', 'Jul', 'Aou', 'Sep', 'Oct', 'Nov', 'Dec']
    today = date.today()
    months = []
    for i in range(5, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        months.append((y, m))

    by_month_count    = OrderedDict()
    by_month_revenue  = OrderedDict()
    for (y, m) in months:
        key = f"{mois_labels_fr[m-1]} {str(y)[-2:]}"
        by_month_count[key]   = 0
        by_month_revenue[key] = 0

    for r in rendez_vous:
        if (r.date.year, r.date.month) in months:
            key = f"{mois_labels_fr[r.date.month-1]} {str(r.date.year)[-2:]}"
            by_month_count[key] += 1
            if r.statut == 'termine' or r.paiement == 'paye':
                by_month_revenue[key] += r.montant

    chart_monthly = {
        'labels':   list(by_month_count.keys()),
        'rdv':      list(by_month_count.values()),
        'revenus':  list(by_month_revenue.values()),
    }

    # 3) Top patients (5 patients avec le + de RDV)
    from django.db.models import Count
    top_patients_qs = (
        rendez_vous.values('patient__nom', 'patient__prenom')
        .annotate(nb=Count('id'))
        .order_by('-nb')[:5]
    )
    chart_top_patients = {
        'labels': [f"{p['patient__prenom']} {p['patient__nom']}" for p in top_patients_qs],
        'data':   [p['nb'] for p in top_patients_qs],
    }

    charts_data = {
        'status':       chart_status,
        'monthly':      chart_monthly,
        'top_patients': chart_top_patients,
    }

    return render(request, 'medical/doctor_dashboard.html', {
        'medecin':       medecin,
        'rendez_vous':   rendez_vous[:50],
        'stats':         stats,
        'charts_data':   charts_data,
    })


@medecin_login_required
@require_POST
def doctor_change_statut(request, rdv_id):
    """Le medecin change le statut d'un de ses RDV (confirmer / terminer / annuler)."""
    medecin = get_current_medecin(request)
    rdv = get_object_or_404(RendezVous, pk=rdv_id, medecin=medecin)
    data = json.loads(request.body)
    statut = data.get('statut')
    if statut in dict(RendezVous.STATUT_CHOICES):
        rdv.statut = statut
        # Si on termine le RDV, on marque le paiement comme paye par defaut
        if statut == 'termine' and rdv.paiement == 'en_attente':
            rdv.paiement = 'paye'
        rdv.save()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Statut invalide'}, status=400)


@medecin_login_required
@require_POST
def doctor_delete_rdv(request, rdv_id):
    """Le medecin supprime definitivement un de ses RDV."""
    medecin = get_current_medecin(request)
    rdv = get_object_or_404(RendezVous, pk=rdv_id, medecin=medecin)
    rdv.delete()
    return JsonResponse({'success': True})


@medecin_login_required
def doctor_dossier(request, rdv_id):
    """Le medecin remplit le dossier medical (diagnostic / ordonnance / notes) d'un RDV."""
    medecin = get_current_medecin(request)
    rdv = get_object_or_404(RendezVous, pk=rdv_id, medecin=medecin)

    if request.method == 'POST':
        rdv.diagnostic     = request.POST.get('diagnostic', '').strip()
        rdv.ordonnance     = request.POST.get('ordonnance', '').strip()
        rdv.notes_medecin  = request.POST.get('notes_medecin', '').strip()
        rdv.save()
        messages.success(request, "Dossier medical enregistre.")
        return redirect('doctor_dossier', rdv_id=rdv.id)

    return render(request, 'medical/doctor_dossier.html', {'medecin': medecin, 'rdv': rdv})


@utilisateur_login_required
def patient_dossier(request):
    """Le patient consulte son dossier medical complet (tous les RDV avec diagnostics)."""
    utilisateur = get_current_utilisateur(request)
    patient = get_patient(utilisateur)
    if not patient:
        return redirect('client_login')

    rdvs = (
        RendezVous.objects.filter(patient=patient)
        .select_related('medecin')
        .order_by('-date', '-heure')
    )
    # On ne garde que les RDV qui ont quelque chose dans le dossier
    rdvs_avec_dossier = [r for r in rdvs if r.diagnostic or r.ordonnance or r.notes_medecin or r.statut == 'termine']

    return render(request, 'medical/patient_dossier.html', {
        'patient': patient,
        'utilisateur': utilisateur,
        'rdvs': rdvs_avec_dossier,
        'all_rdvs': rdvs,
    })


@medecin_login_required
@require_POST
def doctor_change_prix(request, rdv_id):
    """Le medecin modifie le prix d'un RDV individuel."""
    medecin = get_current_medecin(request)
    rdv = get_object_or_404(RendezVous, pk=rdv_id, medecin=medecin)
    try:
        data = json.loads(request.body)
        montant = int(data.get('montant', 0))
        if montant < 0:
            return JsonResponse({'error': 'Montant negatif interdit.'}, status=400)
        rdv.montant = montant
        rdv.save()
        return JsonResponse({'success': True, 'montant': rdv.montant})
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Montant invalide.'}, status=400)


@medecin_login_required
@require_POST
def doctor_change_prix_default(request):
    """Le medecin modifie son prix de consultation par defaut."""
    medecin = get_current_medecin(request)
    try:
        data = json.loads(request.body)
        montant = int(data.get('prix_consultation', 0))
        if montant < 0:
            return JsonResponse({'error': 'Montant negatif interdit.'}, status=400)
        medecin.prix_consultation = montant
        medecin.save()
        return JsonResponse({'success': True, 'prix_consultation': medecin.prix_consultation})
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Montant invalide.'}, status=400)


@medecin_login_required
def doctor_profile(request):
    """Page profil medecin : modifier ses infos perso, photo, mot de passe."""
    medecin = get_current_medecin(request)
    if not medecin:
        return redirect('doctor_login')

    if request.method == 'POST':
        # Champs simples
        medecin.nom         = request.POST.get('nom', medecin.nom).strip()
        medecin.prenom      = request.POST.get('prenom', medecin.prenom).strip()
        medecin.description = request.POST.get('description', medecin.description).strip()
        medecin.photo_url   = request.POST.get('photo_url', medecin.photo_url).strip()
        try:
            new_prix = int(request.POST.get('prix_consultation', medecin.prix_consultation))
            if new_prix >= 0:
                medecin.prix_consultation = new_prix
        except (ValueError, TypeError):
            pass

        # Changement de mot de passe (optionnel)
        new_pwd = request.POST.get('new_password', '').strip()
        if new_pwd:
            if len(new_pwd) < 4:
                messages.error(request, "Le mot de passe doit faire au moins 4 caracteres.")
            else:
                medecin.motDePasse = make_password(new_pwd)
                messages.success(request, "Mot de passe mis a jour.")

        medecin.save()
        messages.success(request, "Profil enregistre.")
        return redirect('doctor_profile')

    return render(request, 'medical/doctor_profile.html', {'medecin': medecin})


@medecin_login_required
def doctor_calendar(request):
    """Calendrier perso : le medecin coche ses jours indisponibles."""
    medecin = get_current_medecin(request)
    if not medecin:
        return redirect('doctor_login')

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            jours = data.get('jours_indisponibles', [])
            # Validation : que des chaines au format YYYY-MM-DD
            jours_clean = []
            from datetime import datetime
            for j in jours:
                try:
                    datetime.strptime(j, '%Y-%m-%d')
                    jours_clean.append(j)
                except ValueError:
                    continue
            medecin.set_jours_indisponibles(sorted(set(jours_clean)))
            medecin.save()
            return JsonResponse({'success': True, 'count': len(jours_clean)})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    jours_indispo = medecin.get_jours_indisponibles() or []
    return render(request, 'medical/doctor_calendar.html', {
        'medecin': medecin,
        'jours_indisponibles_json': json.dumps(jours_indispo),
    })


# API publique : pour que le client connaisse les jours indispo d'un medecin
def api_jours_indisponibles(request, medecin_id):
    medecin = get_object_or_404(Medecin, pk=medecin_id, actif=True)
    return JsonResponse({
        'medecin_id': medecin.id,
        'jours_indisponibles': medecin.get_jours_indisponibles() or [],
    })


# ─────────────────────────────────────────────
# DASHBOARD ADMIN
# ─────────────────────────────────────────────

@user_passes_test(is_admin, login_url='admin_login')
def admin_dashboard(request):
    stats = {
        'total_medecins':  Medecin.objects.filter(actif=True, ville=MEDECIN_CITY).count(),
        'total_patients':  Patient.objects.count(),
        'total_rdv':       RendezVous.objects.count(),
        'rdv_en_attente':  RendezVous.objects.filter(statut='en_attente').count(),
        'rdv_confirmes':   RendezVous.objects.filter(statut='confirme').count(),
        'rdv_termines':    RendezVous.objects.filter(statut='termine').count(),
        'recettes_totales': sum(
            r.montant for r in RendezVous.objects.filter(statut='termine')
        ),
    }
    derniers_rdv = RendezVous.objects.select_related('patient', 'medecin').order_by('-created_at')[:20]
    medecins     = Medecin.objects.filter(actif=True, ville=MEDECIN_CITY)

    return render(request, 'medical/admin_dashboard.html', {
        'stats':       stats,
        'derniers_rdv': derniers_rdv,
        'medecins':    medecins,
    })


@user_passes_test(is_admin, login_url='admin_login')
def admin_analytics(request):
    medecins = list(
        Medecin.objects.filter(actif=True, ville=MEDECIN_CITY)
        .annotate(
            total_rdv=Count('rdvs', distinct=True),
            rdv_annules=Count('rdvs', filter=Q(rdvs__statut='annule'), distinct=True),
            revenus_termines=Coalesce(Sum('rdvs__montant', filter=Q(rdvs__statut='termine')), 0),
        )
        .order_by('nom', 'prenom')
    )

    rdv_status = {
        item['statut']: item['count']
        for item in RendezVous.objects.values('statut').annotate(count=Count('id'))
    }

    analytics = {
        'rdv_status_labels': ['En attente', 'Confirmes', 'Termines', 'Annules'],
        'rdv_status_values': [
            rdv_status.get('en_attente', 0),
            rdv_status.get('confirme', 0),
            rdv_status.get('termine', 0),
            rdv_status.get('annule', 0),
        ],
        'doctor_labels': [f"Dr. {m.nom} {m.prenom}" for m in medecins],
        'doctor_revenues': [m.revenus_termines or 0 for m in medecins],
        'doctor_appointments': [m.total_rdv or 0 for m in medecins],
        'doctor_cancelled': [m.rdv_annules or 0 for m in medecins],
    }

    return render(request, 'medical/admin_analytics.html', {
        'analytics': json.dumps(analytics),
        'medecins': medecins,
    })


# ─── Pages HTML pour l'admin ───

@user_passes_test(is_admin, login_url='admin_login')
def admin_rdvs(request):
    """Page HTML admin : liste de tous les rendez-vous."""
    rdvs = RendezVous.objects.select_related('patient', 'medecin').order_by('-date', '-heure')

    # Filtres optionnels
    statut_filter = request.GET.get('statut')
    if statut_filter in dict(RendezVous.STATUT_CHOICES):
        rdvs = rdvs.filter(statut=statut_filter)

    return render(request, 'medical/admin_rdvs.html', {
        'rdvs':         rdvs,
        'statut_filter': statut_filter or '',
        'statuts':      RendezVous.STATUT_CHOICES,
    })


@user_passes_test(is_admin, login_url='admin_login')
def admin_medecins(request):
    """Page HTML admin : liste / gestion des medecins."""
    medecins = Medecin.objects.filter(ville=MEDECIN_CITY).order_by('nom', 'prenom')
    return render(request, 'medical/admin_medecins.html', {
        'medecins': medecins,
        'specialites': Specialite.choices,
    })


@user_passes_test(is_admin, login_url='admin_login')
def admin_doctor_report(request, medecin_id):
    """Rapport detaille (lecture seule) sur un medecin specifique."""
    from collections import OrderedDict
    from datetime import date as date_cls, datetime as datetime_cls
    from django.db.models import Count

    medecin = get_object_or_404(Medecin, pk=medecin_id)
    rdvs = RendezVous.objects.filter(medecin=medecin).select_related('patient').order_by('-date', '-heure')

    # Stats globales
    recettes = sum(r.montant for r in rdvs if r.statut == 'termine' or r.paiement == 'paye')
    stats = {
        'total_rdv':       rdvs.count(),
        'rdv_en_attente':  rdvs.filter(statut='en_attente').count(),
        'rdv_confirmes':   rdvs.filter(statut='confirme').count(),
        'rdv_termines':    rdvs.filter(statut='termine').count(),
        'rdv_annules':     rdvs.filter(statut='annule').count(),
        'patients_uniques': rdvs.values('patient_id').distinct().count(),
        'recettes_totales': recettes,
        'taux_annulation': round(rdvs.filter(statut='annule').count() / rdvs.count() * 100, 1) if rdvs.count() else 0,
    }

    # Donnees pour les graphiques (6 derniers mois)
    mois_labels_fr = ['Jan', 'Fev', 'Mar', 'Avr', 'Mai', 'Jun', 'Jul', 'Aou', 'Sep', 'Oct', 'Nov', 'Dec']
    today = date_cls.today()
    months = []
    for i in range(5, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12; y -= 1
        months.append((y, m))

    by_month_count = OrderedDict()
    by_month_revenue = OrderedDict()
    for (y, m) in months:
        key = f"{mois_labels_fr[m-1]} {str(y)[-2:]}"
        by_month_count[key] = 0
        by_month_revenue[key] = 0
    for r in rdvs:
        if (r.date.year, r.date.month) in months:
            key = f"{mois_labels_fr[r.date.month-1]} {str(r.date.year)[-2:]}"
            by_month_count[key] += 1
            if r.statut == 'termine' or r.paiement == 'paye':
                by_month_revenue[key] += r.montant

    top_patients_qs = (
        rdvs.values('patient__nom', 'patient__prenom', 'patient__email')
        .annotate(nb=Count('id'))
        .order_by('-nb')[:10]
    )
    top_patients = [
        {'nom': f"{p['patient__prenom']} {p['patient__nom']}", 'email': p['patient__email'], 'nb': p['nb']}
        for p in top_patients_qs
    ]

    chart_data = {
        'status_labels': ['En attente', 'Confirmes', 'Termines', 'Annules'],
        'status_values': [stats['rdv_en_attente'], stats['rdv_confirmes'], stats['rdv_termines'], stats['rdv_annules']],
        'monthly_labels': list(by_month_count.keys()),
        'monthly_rdv':    list(by_month_count.values()),
        'monthly_revenue': list(by_month_revenue.values()),
    }

    return render(request, 'medical/admin_doctor_report.html', {
        'medecin':      medecin,
        'rdvs':         rdvs,
        'stats':        stats,
        'top_patients': top_patients,
        'chart_data':   chart_data,
        'today':        today,
        'now':          datetime_cls.now(),  # pour l'horodatage du rapport
    })


# Helper : import necessaire pour Specialite
from .models import Specialite


# ─── API JSON pour l'admin ───

@user_passes_test(is_admin, login_url='admin_login')
def api_medecins(request):
    """GET: liste | POST: créer"""
    if request.method == 'GET':
        # On expose les champs admin SAUF le mot de passe (jamais !)
        data = list(Medecin.objects.filter(actif=True, ville=MEDECIN_CITY).values(
            'id', 'nom', 'prenom', 'specialite', 'photo_url', 'description',
            'note', 'latitude', 'longitude', 'ville', 'actif', 'email',
            'prix_consultation', 'jours_indisponibles'
        ))
        return JsonResponse(data, safe=False)

    if request.method == 'POST':
        d = json.loads(request.body)
        latitude, longitude = normalize_casablanca_coordinates(d['latitude'], d['longitude'])
        m = Medecin.objects.create(
            nom=d['nom'], prenom=d['prenom'],
            specialite=d['specialite'], photo_url=d.get('photo_url', ''), description=d.get('description', ''), note=d.get('note', 3),
            latitude=latitude, longitude=longitude,
            ville=MEDECIN_CITY,
        )
        return JsonResponse({'success': True, 'id': m.id})


@user_passes_test(is_admin, login_url='admin_login')
def api_medecin_detail(request, medecin_id):
    """PUT: modifier | DELETE: désactiver"""
    medecin = get_object_or_404(Medecin, pk=medecin_id, ville=MEDECIN_CITY)

    if request.method == 'PUT':
        d = json.loads(request.body)
        for field in ['nom', 'prenom', 'specialite', 'photo_url', 'description', 'note', 'latitude', 'longitude']:
            if field in d:
                setattr(medecin, field, d[field])
        medecin.latitude, medecin.longitude = normalize_casablanca_coordinates(
            medecin.latitude, medecin.longitude
        )
        medecin.ville = MEDECIN_CITY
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
    """L'administrateur n'a PAS le droit de modifier le statut d'un RDV.
    Seul le medecin concerne peut le faire (via /medecin/rdv/<id>/statut/)."""
    return JsonResponse({
        'error': "L'administrateur n'a pas le droit de modifier le statut d'un rendez-vous. "
                 "Seul le medecin concerne peut le faire."
    }, status=403)
