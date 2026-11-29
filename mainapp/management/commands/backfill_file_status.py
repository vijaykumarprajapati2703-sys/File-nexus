from django.core.management.base import BaseCommand
from mainapp.models import File, FileMovement


class Command(BaseCommand):
    help = (
        "One-time fix for files that were forwarded/returned/closed "
        "BEFORE the status-tracking bug was fixed. Those files were left "
        "with status='OPEN' forever because nothing ever set them to "
        "IN_PROGRESS or CLOSED. This looks at each file's movement "
        "history and corrects its status so dashboards/charts show "
        "correct Open / In Progress / Closed counts."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would change without saving anything.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        updated = 0

        for file in File.objects.all():
            old_status = file.status
            new_status = old_status

            has_close = file.movements.filter(action="CLOSE").exists()
            has_move = file.movements.filter(action__in=["FORWARD", "RETURN"]).exists()

            if has_close:
                new_status = "CLOSED"
            elif has_move:
                new_status = "IN_PROGRESS"
            else:
                new_status = "OPEN"

            if new_status != old_status:
                updated += 1
                self.stdout.write(
                    f"File {file.file_no}: {old_status} -> {new_status}"
                )
                if not dry_run:
                    file.status = new_status
                    file.save(update_fields=["status"])

        if dry_run:
            self.stdout.write(self.style.WARNING(
                f"[DRY RUN] {updated} file(s) would be updated. "
                f"Run without --dry-run to apply."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"Done. {updated} file(s) updated."
            ))
