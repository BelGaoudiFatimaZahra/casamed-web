"""
Migration vide — la table `utilisateur` existe deja en base.
Le modele Django Utilisateur a `managed = False`, donc aucune operation
de schema n'est necessaire ici.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0007_alter_medecin_jours_indisponibles'),
    ]

    operations = []
