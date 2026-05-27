from django import forms
from .models import Patient, RendezVous, Medecin


class LoginForm(forms.Form):
    email    = forms.EmailField(label='Email', widget=forms.EmailInput(attrs={'placeholder': 'Email'}))
    password = forms.CharField(label='Mot de passe', widget=forms.PasswordInput(attrs={'placeholder': 'Mot de passe'}))


class RegisterForm(forms.ModelForm):
    password  = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Mot de passe'}))
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Confirmer le mot de passe'}), label='Confirmer')

    class Meta:
        model  = Patient
        fields = ['nom', 'prenom', 'email', 'tel', 'ville']
        widgets = {
            'nom':    forms.TextInput(attrs={'placeholder': 'Nom'}),
            'prenom': forms.TextInput(attrs={'placeholder': 'Prénom'}),
            'email':  forms.EmailInput(attrs={'placeholder': 'Email'}),
            'tel':    forms.TextInput(attrs={'placeholder': 'Téléphone'}),
            'ville':  forms.TextInput(attrs={'placeholder': 'Ville'}),
        }

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned


class RendezVousForm(forms.ModelForm):
    class Meta:
        model  = RendezVous
        fields = ['medecin', 'date', 'heure', 'montant']
        widgets = {
            'date':  forms.DateInput(attrs={'type': 'date'}),
            'heure': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        cleaned = super().clean()
        medecin = cleaned.get('medecin')
        date    = cleaned.get('date')
        heure   = cleaned.get('heure')
        if medecin and date and heure:
            conflict = RendezVous.objects.filter(
                medecin=medecin, date=date, heure=heure
            ).exclude(statut='annule')
            if conflict.exists():
                raise forms.ValidationError("Ce créneau est déjà réservé pour ce médecin.")
        return cleaned
