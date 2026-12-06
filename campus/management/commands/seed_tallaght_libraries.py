from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand
from django.db import transaction

from campus.models import Facility


class Command(BaseCommand):
    help = "Add the two Tallaght libraries used in the demo."

    @transaction.atomic
    def handle(self, *args, **options):
        libraries = [
            ("TU Dublin Tallaght Library", "campus", -6.36564, 53.29108),
            ("County Library, Tallaght", "public", -6.37358, 53.28825),
        ]

        for name, library_type, longitude, latitude in libraries:
            facility, created = Facility.objects.get_or_create(
                name=name,
                category="library",
                defaults={
                    "library_type": library_type,
                    "location": Point(longitude, latitude, srid=4326),
                },
            )
            result = "Added" if created else "Already exists"
            self.stdout.write(f"{result}: {facility.name}")