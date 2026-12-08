from django.contrib.gis.geos import Point, Polygon
from django.core.management.base import BaseCommand
from django.db import transaction

from campus.models import Facility, CampusArea

### This script adds the two Tallaght libraries used in the demo.
class Command(BaseCommand):
    help = "Add the two Tallaght libraries used in the demo."

    @transaction.atomic
    def handle(self, *args, **options):

        boundary = Polygon.from_bbox((-6.3680, 53.2892, -6.3600, 53.2932))
        boundary.srid = 4326

        CampusArea.objects.get_or_create(
            name="TU Dublin Tallaght",
            defaults={
                "description": "Approximate campus search area for the demo.",
                "boundary": boundary,
            },
        )
        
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