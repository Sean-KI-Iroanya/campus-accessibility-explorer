from django.contrib.gis.geos import Point
from django.db import transaction

from campus.models import Facility

### This script adds campus libraries to the database.
libraries = [
    ("TU Dublin Tallaght Library", -6.365640, 53.291080),
    ("Eavan Boland Library", -6.256148, 53.343729),
    ("John and Aileen O’Reilly Library", -6.254580, 53.384200),
    ("James Joyce Library", -6.222623, 53.306887),
    ("John Paul II Library", -6.599321, 53.381457),
]

# Use a transaction to ensure that all operations are atomic
with transaction.atomic():
    for name, longitude, latitude in libraries:
        _, created = Facility.objects.get_or_create(
            name=name,
            category="library",
            defaults={
                "location": Point(longitude, latitude, srid=4326),
                "library_type": "campus",
            },
        )
        print(f"{'Added' if created else 'Already present'}: {name}")