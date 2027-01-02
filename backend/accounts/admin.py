from allauth.account.admin import EmailAddressAdmin
from allauth.account.models import EmailAddress
from allauth.socialaccount.admin import SocialAccountAdmin, SocialAppAdmin, SocialTokenAdmin
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from django.contrib import admin

from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(admin.ModelAdmin):
    list_display = ("email", "nom", "prenom", "telephone", "is_active", "is_staff", "date_inscription")
    search_fields = ("email", "nom", "prenom", "telephone")
    list_filter = ("is_staff", "is_active")
    date_hierarchy = "date_inscription"
    readonly_fields = ("date_inscription",)
    exclude = ("password",)


# Les tables techniques d'allauth restent accessibles, mais hors du tableau de bord (django-kora).
for modele, classe in (
    (EmailAddress, EmailAddressAdmin),
    (SocialAccount, SocialAccountAdmin),
    (SocialApp, SocialAppAdmin),
    (SocialToken, SocialTokenAdmin),
):
    admin.site.unregister(modele)
    admin.site.register(modele, type(classe.__name__, (classe,), {"kora_dashboard": False}))
