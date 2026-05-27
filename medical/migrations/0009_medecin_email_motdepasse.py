from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0008_utilisateur'),
    ]

    operations = [
        migrations.AddField(
            model_name='medecin',
            name='email',
            field=models.EmailField(blank=True, db_index=True, default='', max_length=254),
        ),
        migrations.AddField(
            model_name='medecin',
            name='motDePasse',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
    ]
