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

    # Auth admin
    path('admin-login/',        views.admin_login,    name='admin_login'),
    path('admin-logout/',       views.admin_logout,   name='admin_logout'),

    # Dashboard admin
    path('admin-dashboard/',    views.admin_dashboard, name='admin_dashboard'),

    # API JSON pour l'admin
    path('api/medecins/',                       views.api_medecins,       name='api_medecins'),
    path('api/medecins/<int:medecin_id>/',      views.api_medecin_detail, name='api_medecin_detail'),
    path('api/rdvs/',                           views.api_rdv_list,       name='api_rdv_list'),
    path('api/rdvs/<int:rdv_id>/statut/',       views.api_rdv_statut,     name='api_rdv_statut'),
]
