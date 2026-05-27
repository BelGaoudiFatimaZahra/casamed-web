import json

from django.db import models
from django.utils.translation import gettext_lazy as _


class Utilisateur(models.Model):
    """Table utilisateur (existe deja en base — Django ne fait que lire/ecrire)."""
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    motDePasse = models.CharField(max_length=255)

    class Meta:
        db_table = 'utilisateur'
        managed = False  # La table existe deja, Django ne la cree pas

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    @property
    def nom_complet(self):
        return f"{self.nom} {self.prenom}"


class Specialite(models.TextChoices):
    CARDIOLOGUE   = 'Cardiologue',   'Cardiologue'
    DERMATOLOGUE  = 'Dermatologue',  'Dermatologue'
    GENERALISTE   = 'Généraliste',   'Généraliste'
    PEDIATRE      = 'Pédiatre',      'Pédiatre'
    DENTISTE      = 'Dentiste',      'Dentiste'
    OPHTALMOLOGUE = 'Ophtalmologue', 'Ophtalmologue'
    PSYCHIATRE    = 'Psychiatre',    'Psychiatre'
    RHUMATOLOGUE  = 'Rhumatologue',  'Rhumatologue'
    GYNECOLOGUE   = 'Gynécologue',   'Gynécologue'
    NEUROLOGUE    = 'Neurologue',    'Neurologue'
    ORL           = 'ORL',           'ORL'


class Medecin(models.Model):
    nom        = models.CharField(max_length=100)
    prenom     = models.CharField(max_length=100)
    specialite = models.CharField(max_length=100, choices=Specialite.choices)
    photo_url  = models.URLField(blank=True, default='')
    description = models.TextField(blank=True, default='')
    note       = models.IntegerField(default=3, choices=[(i, i) for i in range(1, 6)])
    latitude   = models.FloatField()
    longitude  = models.FloatField()
    ville      = models.CharField(max_length=100, default='Casablanca')
    actif      = models.BooleanField(default=True)
    # Champs de connexion pour l'espace medecin
    email      = models.EmailField(blank=True, default='', db_index=True)
    motDePasse = models.CharField(max_length=255, blank=True, default='')
    # Prix de consultation par defaut (DH)
    prix_consultation = models.IntegerField(default=300, help_text="Prix par defaut applique aux nouveaux RDV.")
    jours_indisponibles = models.TextField(
        blank=True,
        null=True,
        help_text="Jours où le médecin est indisponible, stockés en JSON."
    )

    class Meta:
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"Dr. {self.nom} {self.prenom} — {self.specialite}"

    @property
    def nom_complet(self):
        return f"Dr. {self.nom} {self.prenom}"

    def get_jours_indisponibles(self):
        """Retourne les jours indisponibles sous forme de liste."""
        if not self.jours_indisponibles:
            return []
        return json.loads(self.jours_indisponibles)

    def set_jours_indisponibles(self, jours):
        """Définit les jours indisponibles à partir d'une liste."""
        self.jours_indisponibles = json.dumps(jours)


class Patient(models.Model):
    nom    = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email  = models.EmailField(unique=True)
    tel    = models.CharField(max_length=20)
    age    = models.IntegerField(null=True, blank=True)
    ville  = models.CharField(max_length=100, default='Casablanca')

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    @property
    def nom_complet(self):
        return f"{self.nom} {self.prenom}"


class RendezVous(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('confirme',   'Confirmé'),
        ('annule',     'Annulé'),
        ('termine',    'Terminé'),
    ]

    PAIEMENT_CHOICES = [
        ('en_attente', 'En attente'),
        ('paye',       'Payé'),
        ('rembourse',  'Remboursé'),
    ]

    patient           = models.ForeignKey(Patient,  on_delete=models.CASCADE, related_name='rdvs')
    medecin           = models.ForeignKey(Medecin,  on_delete=models.CASCADE, related_name='rdvs')
    date              = models.DateField()
    heure             = models.TimeField()
    statut            = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    paiement          = models.CharField(max_length=50, choices=PAIEMENT_CHOICES, default='en_attente')
    montant           = models.IntegerField(default=300)
    motif_reclamation = models.TextField(blank=True, default='')
    avis_laisse       = models.BooleanField(default=False)
    note              = models.IntegerField(null=True, blank=True)
    commentaire       = models.TextField(blank=True, default='')
    created_at        = models.DateTimeField(auto_now_add=True)

    # Dossier medical : rempli par le medecin apres la consultation
    diagnostic        = models.TextField(blank=True, default='', help_text="Diagnostic etabli par le medecin")
    ordonnance        = models.TextField(blank=True, default='', help_text="Prescriptions / ordonnance")
    notes_medecin     = models.TextField(blank=True, default='', help_text="Notes privees du medecin (visible aussi par le patient)")

    class Meta:
        ordering = ['-date', '-heure']

    def __str__(self):
        return f"RDV {self.patient} → {self.medecin} le {self.date} à {self.heure}"
