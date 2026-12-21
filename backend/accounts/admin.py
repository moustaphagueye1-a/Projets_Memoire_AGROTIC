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
