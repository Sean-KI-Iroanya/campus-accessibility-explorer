from django.contrib.gis.geos import Polygon
from django.db import transaction

from campus.models import CampusArea

# Each rectangle is west, south, east, north. GeoDjango takes longitude first.
campuses = {
    "Tallaght Campus Area": (-6.3664, 53.2889, -6.3585, 53.2930),
    "Trinity College Dublin": (-6.2596, 53.3415, -6.2477, 53.3453),
    "DCU Glasnevin": (-6.2635, 53.3832, -6.2515, 53.3885),
    "UCD Belfield": (-6.2350, 53.3000, -6.2150, 53.3130),
    "Maynooth University": (-6.6150, 53.3760, -6.5980, 53.3870),
}

with transaction.atomic():
    for name, bounds in campuses.items():
        # Reuse an existing Tallaght area if it was seeded under another name.
        if name == "Tallaght Campus Area":
            existing = list(
                CampusArea.objects.filter(name__icontains="Tallaght")
                .values_list("name", flat=True)
            )
            if existing:
                print(f"Tallaght already present: {', '.join(existing)}")
                continue

        boundary = Polygon.from_bbox(bounds)
        boundary.srid = 4326
        _, created = CampusArea.objects.get_or_create(
            name=name,
            defaults={
                "description": "Approximate campus search area.",
                "boundary": boundary,
            },
        )
        print(f"{'Added' if created else 'Already present'}: {name}")