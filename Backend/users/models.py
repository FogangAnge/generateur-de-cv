from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from django.conf import settings


class Role(models.Model):
    """Rôle RBAC (user/premium/admin/super_admin)."""

    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Permission(models.Model):
    """Permission RBAC (ex: cv.create, user.read_all)."""

    code = models.CharField(max_length=120, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class RolePermission(models.Model):
    """Association entre un rôle et une permission."""

    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="permission_roles")

    class Meta:
        unique_together = [("role", "permission")]
        indexes = [models.Index(fields=["role", "permission"])]

    def __str__(self):
        return f"{self.role.name}:{self.permission.code}"


class UserRole(models.TextChoices):
    """Niveaux de rôle RBAC (stockés dans la base)."""

    USER = "user", "Utilisateur"
    PREMIUM = "premium", "Premium"
    ADMIN = "admin", "Admin"
    SUPER_ADMIN = "super_admin", "Super-admin"


class UserManager(BaseUserManager):
    """Manager pour le modèle utilisateur personnalisé."""

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("Email est obligatoire")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("role", UserRole.USER)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("role", UserRole.SUPER_ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Utilisateur de Profolio (RBAC + verrouillage compte).

    - `role` gère les permissions métier (USER/PREMIUM/ADMIN/SUPER_ADMIN).
    - `is_locked` + `locked_at` permettent de bloquer le login après tentatives échouées.
    """

    username = models.CharField(max_length=150, blank=True)
    email = models.EmailField(unique=True)

    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.USER)
    roles = models.ManyToManyField(Role, blank=True, related_name="users", through="UserRoleMembership")

    is_locked = models.BooleanField(default=False)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_at = models.DateTimeField(null=True, blank=True)
    lock_reason = models.CharField(max_length=255, blank=True, default="")

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    def lock(self, reason: str):
        self.is_locked = True
        self.lock_reason = reason[:255]
        self.locked_at = timezone.now()
        self.save(update_fields=["is_locked", "lock_reason", "locked_at"])

    def unlock(self):
        self.is_locked = False
        self.failed_attempts = 0
        self.lock_reason = ""
        self.locked_at = None
        self.save(update_fields=["is_locked", "failed_attempts", "lock_reason", "locked_at"])

    @property
    def is_premium(self) -> bool:
        return self.role in {UserRole.PREMIUM}

    @property
    def is_admin_role(self) -> bool:
        return self.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}


class LoginAttempt(models.Model):
    """
    Tentatives de login échouées, utilisées pour verrouiller un compte.

    On stocke un agrégat par `user` + `identifier` + IP pour éviter de créer un
    enregistrement à chaque échec (plus simple pour un MVP).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="login_attempts",
    )
    identifier = models.CharField(
        max_length=255,
        help_text="Email/username tenté côté client pour associer les échecs.",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    attempt_count = models.PositiveIntegerField(default=0)
    first_attempt_at = models.DateTimeField(default=timezone.now)
    last_attempt_at = models.DateTimeField(auto_now=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["identifier", "ip_address", "last_attempt_at"]),
        ]

    def __str__(self):
        return f"LoginAttempt(identifier={self.identifier}, ip={self.ip_address}, count={self.attempt_count})"


class UserRoleMembership(models.Model):
    """Table pivot explicite User<->Role (audit et extensibilité)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "role")]
        indexes = [models.Index(fields=["user", "role"])]

    def __str__(self):
        return f"{self.user_id}:{self.role_id}"
