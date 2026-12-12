
# ============================================================
# IMPORTATIONS
# ============================================================

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin
)

from django.core.validators import RegexValidator
from django.db import models
from django.core.exceptions import ValidationError


# ============================================================
# MANAGER : GESTION DE LA CRÉATION DES UTILISATEURS
# ============================================================

class UtilisateurManager(BaseUserManager):

    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):

        # Vérifier la présence de l'adresse email
        if not email:
            raise ValueError("L'adresse email est obligatoire.")

        # Vérifier la présence du numéro de téléphone
        if not extra_fields.get("telephone"):
            raise ValueError("Le numéro de téléphone est obligatoire.")

        # Normaliser l'adresse email
        email = self.normalize_email(email).lower()

        # Créer l'utilisateur en mémoire
        user = self.model(
            email=email,
            **extra_fields
        )

        # Vérifier les champs du modèle
        user.full_clean(exclude=["password"])

        # Hacher le mot de passe
        user.set_password(password)

        # Enregistrer l'utilisateur
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password, **extra_fields):

        # Définir les permissions administrateur
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        # Vérifier les permissions
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        # Vérifier le mot de passe
        if not password:
            raise ValueError("Un mot de passe est obligatoire.")

        return self.create_user(email, password, **extra_fields)


# ============================================================
# MODÈLE UTILISATEUR
# ============================================================

class Utilisateur(AbstractBaseUser, PermissionsMixin):

    # Adresse email : identifiant de connexion
    email = models.EmailField(
        unique=True
    )

    # Informations personnelles
    nom = models.CharField(
        max_length=100
    )

    prenom = models.CharField(
        max_length=100
    )

    # Numéro de téléphone sénégalais obligatoire
    telephone = models.CharField(
        max_length=13,
        unique=True,
        null=True,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+221\d{9}$",
                message="Format attendu : +221 suivi de 9 chiffres."
            )
        ]
    )
   

    # Gestion du compte
    is_active = models.BooleanField(
        default=True
    )

    is_staff = models.BooleanField(
        default=False
    )

    # Date d'inscription automatique
    date_inscription = models.DateTimeField(
        auto_now_add=True
    )

    # Association du manager
    objects = UtilisateurManager()

    # Configuration de l'authentification
    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = [
        "nom",
        "prenom",
        "telephone"
    ]

    EMAIL_FIELD = "email"
    def save(self, *args, **kwargs):
        # Un numéro vide devient NULL, pour éviter les faux doublons
        self.telephone = self.telephone or None
        super().save(*args, **kwargs)

    # Représentation de l'utilisateur
    def __str__(self):
        return self.email

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ["-date_inscription"]
