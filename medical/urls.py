from django.urls import path
from . import views

urlpatterns = [
    # Portail
    path('',                    views.portal,         name='portal'),

    # Auth client
    path('login/',              views.client_login,   name='client_login'),
    path('logout/',             views.client_logout,  name='client_logout'),

    # Espace client
    path('dashboard/',          views.client_dashboard, name='client_dashboard'),
    path('rdv/prendre/',        views.prendre_rdv,      name='prendre_rdv'),
    path('rdv/<int:rdv_id>/annuler/', views.annuler_rdv, name='annuler_rdv'),
    path('rdv/<int:rdv_id>/avis/',    views.laisser_avis, name='laisser_avis'),

    # Espace medecin
    path('medecin/login/',         views.doctor_login,    name='doctor_login'),
    path('medecin/logout/',        views.doctor_logout,   name='doctor_logout'),
    path('medecin/dashboard/',     views.doctor_dashboard, name='doctor_dashboard'),
    path('medecin/rdv/<int:rdv_id>/statut/',    views.doctor_change_statut, name='doctor_change_statut'),
    path('medecin/rdv/<int:rdv_id>/supprimer/', views.doctor_delete_rdv,    name='doctor_delete_rdv'),
    path('medecin/rdv/<int:rdv_id>/prix/',      views.doctor_change_prix,   name='doctor_change_prix'),
    path('medecin/prix-consultation/',          views.doctor_change_prix_default, name='doctor_change_prix_default'),
    path('medecin/calendrier/',                 views.doctor_calendar,      name='doctor_calendar'),
    path('medecin/profil/',                     views.doctor_profile,       name='doctor_profile'),
    path('medecin/rdv/<int:rdv_id>/dossier/',   views.doctor_dossier,       name='doctor_dossier'),
    path('mon-dossier/',                        views.patient_dossier,      name='patient_dossier'),
    path('api/medecins/<int:medecin_id>/jours-indisponibles/', views.api_jours_indisponibles, name='api_jours_indisponibles'),

    # Auth admin
    path('admin-login/',        views.admin_login,    name='admin_login'),
    path('admin-logout/',       views.admin_logout,   name='admin_logout'),

    # Dashboard admin
    path('admin-dashboard/',    views.admin_dashboard, name='admin_dashboard'),
    path('admin-analytics/',    views.admin_analytics, name='admin_analytics'),
    path('admin-rdvs/',         views.admin_rdvs,      name='admin_rdvs'),
    path('admin-medecins/',     views.admin_medecins,  name='admin_medecins'),
    path('admin-medecins/<int:medecin_id>/rapport/', views.admin_doctor_report, name='admin_doctor_report'),

    # API JSON pour l'admin
    path('api/medecins/',                       views.api_medecins,       name='api_medecins'),
    path('api/medecins/<int:medecin_id>/',      views.api_medecin_detail, name='api_medecin_detail'),
    path('api/rdvs/',                           views.api_rdv_list,       name='api_rdv_list'),
    path('api/rdvs/<int:rdv_id>/statut/',       views.api_rdv_statut,     name='api_rdv_statut'),
]
