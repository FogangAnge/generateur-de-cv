from django.core.management.base import BaseCommand

from users.models import Permission, Role, RolePermission
from users.services.rbac import DEFAULT_PERMISSION_MATRIX


class Command(BaseCommand):
    help = "Seed rôles/permissions RBAC et leurs associations."

    def handle(self, *args, **options):
        role_descriptions = {
            "user": "Utilisateur standard",
            "premium": "Utilisateur premium",
            "admin": "Administrateur",
            "super_admin": "Super administrateur",
        }

        # 1) Rôles
        roles = {}
        for name, desc in role_descriptions.items():
            role, _ = Role.objects.update_or_create(name=name, defaults={"description": desc})
            roles[name] = role

        # 2) Permissions (union de la matrice)
        all_codes = sorted({code for codes in DEFAULT_PERMISSION_MATRIX.values() for code in codes})
        for code in all_codes:
            Permission.objects.update_or_create(
                code=code,
                defaults={"description": f"Permission {code}"},
            )

        # 3) Mapping rôle -> permissions
        created_links = 0
        for role_name, codes in DEFAULT_PERMISSION_MATRIX.items():
            role = roles[role_name]
            perms = Permission.objects.filter(code__in=codes)
            for perm in perms:
                _, created = RolePermission.objects.get_or_create(role=role, permission=perm)
                if created:
                    created_links += 1

        self.stdout.write(self.style.SUCCESS("RBAC seed terminé."))
        self.stdout.write(f"Rôles: {Role.objects.count()} | Permissions: {Permission.objects.count()}")
        self.stdout.write(f"Nouvelles associations rôle-permission: {created_links}")

