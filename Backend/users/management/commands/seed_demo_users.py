import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from users.models import Role, UserRole


class Command(BaseCommand):
    help = "Crée des comptes de démo (user/admin/super-admin) pour tester rapidement l'accès."

    def handle(self, *args, **options):
        User = get_user_model()

        password = os.environ.get("DEMO_USER_PASSWORD", "Prince2018")

        demo_users = [
            {"email": "demo.user@profolio.dev", "role": UserRole.USER, "username": "demo.user"},
            {"email": "demo.admin@profolio.dev", "role": UserRole.ADMIN, "username": "demo.admin"},
            {"email": "demo.superadmin@profolio.dev", "role": UserRole.SUPER_ADMIN, "username": "demo.superadmin"},
        ]

        created = 0
        for item in demo_users:
            user, was_created = User.objects.get_or_create(
                email=item["email"],
                defaults={
                    "username": item["username"],
                    "role": item["role"],
                },
            )
            if was_created:
                created += 1
            else:
                # Met à jour pour garder l'état cohérent
                user.username = item["username"]
                user.role = item["role"]

            # Re-set mot de passe pour être sûr
            user.set_password(password)
            user.is_locked = False
            user.save()

            # Sync RBAC M2M (nouveau système)
            role_obj, _ = Role.objects.get_or_create(
                name=item["role"],
                defaults={"description": f"Role {item['role']}"},
            )
            user.roles.set([role_obj])

        self.stdout.write(self.style.SUCCESS(f"OK - Comptes démo prêts. Créés: {created}."))
        self.stdout.write(f"Mot de passe démo: {password}")
        self.stdout.write("Emails démo:")
        for item in demo_users:
            self.stdout.write(f"- {item['email']} ({item['role']})")

