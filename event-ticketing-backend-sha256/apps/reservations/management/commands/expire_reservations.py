from django.core.management.base import BaseCommand

from apps.reservations.services import expire_due_reservations


class Command(BaseCommand):
    help = "Release temporary seat holds whose reservation has expired."

    def handle(self, *args, **options):
        count = expire_due_reservations()
        self.stdout.write(
            self.style.SUCCESS(f"Expired and released {count} reservation(s).")
        )
