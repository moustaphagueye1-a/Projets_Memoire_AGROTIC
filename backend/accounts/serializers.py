from dj_rest_auth.registration.serializers import RegisterSerializer
from rest_framework import serializers

from .models import Utilisateur


class CustomRegisterSerializer(RegisterSerializer):
    # Pas de username : la connexion se fait par email
    username = None

    # Champs supplémentaires exigés par le modèle Utilisateur
    nom = serializers.CharField(max_length=100)
    prenom = serializers.CharField(max_length=100)
    telephone = serializers.RegexField(
        regex=r"^\+221\d{9}$",
        max_length=13,
        error_messages={"invalid": "Format attendu : +221 suivi de 9 chiffres."},
    )

    def validate_telephone(self, value):
        # Le numéro doit être unique
        if Utilisateur.objects.filter(telephone=value).exists():
            raise serializers.ValidationError("Ce numéro est déjà utilisé.")
        return value
    def validate_email(self, value):
        # L'email doit être unique (insensible à la casse)
        email = super().validate_email(value)
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email

    
    
    

    

    def save(self, request):
        # Crée l'utilisateur (email + mot de passe) via allauth
        user = super().save(request)

        # Ajoute les champs personnalisés
        user.nom = self.validated_data["nom"]
        user.prenom = self.validated_data["prenom"]
        user.telephone = self.validated_data["telephone"]
        user.save()

        return user