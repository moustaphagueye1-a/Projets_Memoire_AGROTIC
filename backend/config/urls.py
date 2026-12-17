from django.contrib import admin
from django.urls import path, include

from accounts.views import GoogleLogin

from alerte_debut.views import AlerteSemisView, DonneeView, FonctionView, ZoneView
from alerte_debut.views import FenetreSemisView



urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('dj_rest_auth.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    path('api/auth/google/', GoogleLogin.as_view(), name='google_login'),
    path('api/alerte/semis/', AlerteSemisView.as_view()),
    path('api/alerte/fenetre/', FenetreSemisView.as_view()),
    path('api/zone/', ZoneView.as_view()),
    path('api/exploitation/', include('exploitation.urls')),
    path('api/donnees/<str:nom>/', DonneeView.as_view()),
    path('api/fonctions/<str:nom>/', FonctionView.as_view()),
    path('api/recolte/', include('alerte_recolte.urls')),
    path('api/pauses/', include('pauses_seches.urls')),
    
]