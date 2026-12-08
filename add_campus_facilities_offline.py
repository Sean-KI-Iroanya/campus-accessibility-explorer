"""Load documented campus facilities from fixed coordinates without a network request."""

from django.contrib.gis.geos import Point
from django.db import transaction

from campus.models import Facility


# Each entry has a name, category, longitude, latitude, note, and source URLs.
FACILITIES = [
    (
        "The Hidden Gym (Grangegorman Lower)", "gym", -6.27949, 53.35088,
        "Gym near TU Dublin Grangegorman. Check visitor access with the venue.",
        "https://mapcarta.com/N5310242683",
    ),
    (
        "Two Boys Brew (near Grangegorman)", "cafe", -6.27154, 53.36083,
        "Café in nearby Phibsborough.",
        "https://mapcarta.com/N6068432985",
    ),
    (
        "The Cube Canteen (TU Dublin Tallaght)", "restaurant", -6.36564, 53.29108,
        "Approximate main-building pin. The canteen is in room TM-079.",
        "https://www.ittdublin.ie/explore/our-campuses/tallaght/eating-on-campus/",
    ),
    (
        "Students' Union (TU Dublin Tallaght)", "social", -6.36350, 53.28968,
        "Students' Union building. Check the union for events and access.",
        "https://mapcarta.com/W51178362",
    ),
    (
        "Synergy Centre (TU Dublin Tallaght)", "other", -6.36159, 53.29012,
        "University building on the Tallaght campus.",
        "https://mapcarta.com/W49870841",
    ),
    (
        "Trinity College Sports Centre", "gym", -6.24994, 53.34397,
        "Sports centre. Check membership and visitor access with Trinity Sport.",
        "https://mapcarta.com/W105802903",
    ),
    (
        "The Buttery (Trinity College Dublin)", "restaurant", -6.25738, 53.34498,
        "Campus food outlet in the Dining Hall building.",
        "https://www.tcd.ie/Maps/map.php?b=22&i=a29\nhttps://mapcarta.com/N877772681",
    ),
    (
        "Samuel Beckett Centre (Trinity College Dublin)", "social", -6.25422, 53.34483,
        "Theatre venue. Check Trinity for scheduled events.",
        "https://mapcarta.com/W231340192",
    ),
    (
        "DCU Sports Complex (Glasnevin)", "gym", -6.257127, 53.385341,
        "Campus sports complex with gym and fitness classes. Membership may apply.",
        "https://www.dcu.ie/dcusport/dcu-sports-complex-glasnevin-campus\nhttps://www.fun.ie/dcu-sport",
    ),
    (
        "Nurse's Cafe (DCU Glasnevin)", "cafe", -6.25457, 53.38571,
        "Campus café near the Alice Reeves Building.",
        "https://mapcarta.com/N2719275787",
    ),
    (
        "DCU Car Park 1 (designated bays)", "parking", -6.25722, 53.38670,
        "Car park pin. AccessAble lists designated bays. Check permit and availability.",
        "https://www.accessable.co.uk/dublin-city-university/glasnevin-campus/access-guides/car-park-1\nhttps://mapcarta.com/W58217646",
    ),
    (
        "UCD Sport and Fitness (Belfield)", "gym", -6.22790, 53.30846,
        "Campus sports and fitness building. Check membership and visitor access.",
        "https://mapcarta.com/W220393260",
    ),
    (
        "UCD Student Centre (Belfield)", "social", -6.22665, 53.30822,
        "Campus student centre. Check UCD for scheduled events.",
        "https://mapcarta.com/W23653356",
    ),
    (
        "Maynooth University Gym", "gym", -6.60369, 53.38488,
        "North Campus gym near the Phoenix Sport Centre.",
        "https://mapcarta.com/N4683327645",
    ),
    (
        "Maynooth Students' Union", "social", -6.60385, 53.38307,
        "North Campus Students' Union building. Check the union for scheduled events.",
        "https://mapcarta.com/W337384277",
    ),

    (
    "Sasta By The River", "restaurant",
    -6.594312888008801, 53.38159603910911,
    "Restaurant near Maynooth University.",
    "https://www.sasta.ie/locations/maynooth/",
    ),
    (
        "GM Hopkins International", "restaurant",
        -6.220698234012784, 53.305394260636724,
        "Dining pin for UCD Belfield.",
        "https://mapcarta.com/W220393260",
    ),
    (
        "Main Restaurant", "restaurant",
        -6.264390646870421, 53.38602452711906,
        "Dining pin for DCU Glasnevin.",
        "https://mapcarta.com/W58217646",
    ),
]


def import_facilities():
    choices = dict(Facility.CATEGORY_CHOICES)
    substitutions = {
        "social": "club" if "club" in choices else "other",
        "cafe": "other",
    }
    count = 0
    with transaction.atomic():
        for name, category, longitude, latitude, note, sources in FACILITIES:
            if category not in choices:
                category = substitutions.get(category, category)
            if category not in choices:
                raise ValueError(f"Add {category!r} to Facility.CATEGORY_CHOICES first.")

            _, created = Facility.objects.get_or_create(
                name=name,
                category=category,
                defaults={
                    "location": Point(longitude, latitude, srid=4326),
                    "description": (
                        f"{note}\nSources: {sources}\n"
                        "Mapped coordinates where applicable: © OpenStreetMap contributors."
                    ),
                },
            )
            count += int(created)
            print(f"{'Added' if created else 'Already present'}: {name}")
    print(f"Added {count} facilities in total.")


import_facilities()
