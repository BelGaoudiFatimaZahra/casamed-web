"""
Script utilitaire — A executer une seule fois apres avoir applique la migration
0008_utilisateur. Cree (ou met a jour) un utilisateur de test.

Usage :
    python manage.py shell < setup_utilisateur.py
"""
from medical.models import Utilisateur, Patient

# Utilisateurs de test à créer
test_users = [
    {'nom': 'Ali',    'prenom': 'Ali',    'email': 'ali@mail.com', 'motDePasse': 'pass1'},
]

for u in test_users:
    obj, created = Utilisateur.objects.update_or_create(
        email=u['email'],
        defaults={
            'nom': u['nom'],
            'prenom': u['prenom'],
            'motDePasse': u['motDePasse'],
        },
    )
    Patient.objects.get_or_create(
        email=u['email'],
        defaults={
            'nom': u['nom'],
            'prenom': u['prenom'],
            'tel': '',
            'ville': 'Casablanca',
        },
    )
    print(f"{'[CREE]' if created else '[MAJ]'} {obj.email} / {u['motDePasse']}")

print("\nUtilisateurs en base :")
for u in Utilisateur.objects.all():
    print(f"  - id={u.id}  email={u.email}  motDePasse={u.motDePasse}")
