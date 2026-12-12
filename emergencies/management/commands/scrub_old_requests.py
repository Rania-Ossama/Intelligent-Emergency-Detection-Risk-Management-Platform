"""
Erase the personal content of old, finished requests - but keep anonymous statistics.

    python manage.py scrub_old_requests --days 30 --dry-run     # see what would happen
    python manage.py scrub_old_requests --days 30               # do it

For every request that is FINISHED (completed, cancelled, rejected, expired, false alarm) and was last
touched more than --days ago, this
  * empties the message text,
  * deletes the whole location history,
  * rounds the stored position to 2 decimals (about 1 km: enough for "which district", useless for "which house"),
  * stamps `scrubbed_at`.
Category, status, timestamps, dispatches and status events stay, so response-time statistics still work.

Run it regularly (Windows Task Scheduler or a cron job), e.g. once a day.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from emergencies.models import EmergencyRequest, LocationUpdate
from emergencies.services import TERMINAL_STATUSES


class Command(BaseCommand):
    help = "Erase message text and exact locations of old, finished emergency requests."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30, help="age (days since last change) after which a finished request is scrubbed")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        cutoff = timezone.now() - timedelta(days=opts["days"])
        todo = EmergencyRequest.objects.filter(
            status__in=TERMINAL_STATUSES, updated_at__lt=cutoff, scrubbed_at__isnull=True
        )
        count = todo.count()
        if opts["dry_run"] or count == 0:
            self.stdout.write(f"{'[dry run] ' if opts['dry_run'] else ''}{count} finished request(s) older than {opts['days']} days to scrub.")
            return

        now = timezone.now()
        with transaction.atomic():
            ids = list(todo.values_list("pk", flat=True))
            deleted_points = LocationUpdate.objects.filter(request_id__in=ids).delete()[0]
            batch = []
            for req in EmergencyRequest.objects.filter(pk__in=ids).iterator(chunk_size=500):
                req.message_text = ""
                req.latitude = round(req.latitude, 2)
                req.longitude = round(req.longitude, 2)
                req.location_accuracy_m = None
                req.scrubbed_at = now
                batch.append(req)
            # bulk_update does not touch updated_at, so the age of the request is preserved
            EmergencyRequest.objects.bulk_update(
                batch, ["message_text", "latitude", "longitude", "location_accuracy_m", "scrubbed_at"], batch_size=500
            )
        self.stdout.write(self.style.SUCCESS(
            f"Scrubbed {len(batch)} request(s); deleted {deleted_points} location point(s)."))
