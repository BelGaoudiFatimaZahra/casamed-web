from django.db import models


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
    note       = models.IntegerField(default=3, choices=[(i, i) for i in range(1, 6)])
    latitude   = models.FloatField()
    longitude  = models.FloatField()
    ville      = models.CharField(max_length=100, default='Casablanca')
    actif      = models.BooleanField(default=True)

    class Meta:
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"Dr. {self.nom} {self.prenom} — {self.specialite}"

    @property
    def nom_complet(self):
        return f"Dr. {self.nom} {self.prenom}"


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

    class Meta:
        ordering = ['-date', '-heure']

    def __str__(self):
        return f"RDV {self.patient} → {self.medecin} le {self.date} à {self.heure}"
