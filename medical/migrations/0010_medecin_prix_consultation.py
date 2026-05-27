from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0009_medecin_email_motdepasse'),
    ]

    operations = [
        migrations.AddField(
            model_name='medecin',
            name='prix_consultation',
            field=models.IntegerField(default=300, help_text='Prix par defaut applique aux nouveaux RDV.'),
        ),
    ]
