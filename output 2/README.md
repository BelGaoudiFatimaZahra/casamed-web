# 🏥 CasaMed — Instructions de démarrage

## 1. Copier les fichiers dans votre projet

Copiez le dossier `medical/` à la racine de votre projet (là où se trouve `manage.py`).

Votre structure finale doit être :
```
medical_appointments/     ← config Django (déjà existant)
medical/                  ← ← ← NOUVEAU (ce dossier)
    __init__.py
    models.py
    views.py
    urls.py
    forms.py
    admin.py
    migrations/
        __init__.py
    templates/
        medical/
            portal.html
            client_login.html
            client_dashboard.html
            admin_login.html
            admin_dashboard.html
manage.py
db.sqlite3
```

---

## 2. Créer et appliquer les migrations

```bash
python manage.py makemigrations medical
python manage.py migrate
```

---

## 3. Importer les médecins depuis le JSON

```bash
python manage.py loaddata medecins.json
```

⚠️  Si erreur "model medical.medecin not found", modifiez medecins.json :
Remplacez  `"model": "medical.medecin"`  →  c'est déjà correct ✅

---

## 4. Créer un superuser admin (si pas encore fait)

```bash
python manage.py createsuperuser
```
→ Username = votre email (ex: admin@casamed.ma)
→ Email    = même email
→ Password = votre choix

---

## 5. Lancer le serveur

```bash
python manage.py runserver
```

---

## 6. URLs disponibles

| URL                              | Description               |
|----------------------------------|---------------------------|
| http://127.0.0.1:8000/           | Portail d'accueil         |
| http://127.0.0.1:8000/login/     | Connexion patient          |
| http://127.0.0.1:8000/dashboard/ | Espace patient (carte RDV)|
| http://127.0.0.1:8000/admin-login/ | Connexion admin          |
| http://127.0.0.1:8000/admin-dashboard/ | Dashboard admin     |
| http://127.0.0.1:8000/api/medecins/ | API JSON médecins      |
| http://127.0.0.1:8000/api/rdvs/  | API JSON rendez-vous       |
| http://127.0.0.1:8000/admin/     | Back-office Django natif   |

---

## 7. Compte admin existant

Username : **mac** (votre superuser dans db.sqlite3)
Email    : rachimhamza64@gmail.com
→ Utilisez cet email pour vous connecter sur /admin-login/

---

## ⚠️ Si erreur "No module named 'medical'"

Vérifiez que `medical` est bien dans INSTALLED_APPS de settings.py :
```python
INSTALLED_APPS = [
    ...
    'medical',   # ← doit être présent
]
```

## ⚠️ Si erreur CSRF / 403

Assurez-vous que votre settings.py contient :
```python
MIDDLEWARE = [
    ...
    'django.middleware.csrf.CsrfViewMiddleware',
    ...
]
```
