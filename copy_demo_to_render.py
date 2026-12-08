from copy import deepcopy
from getpass import getpass

from django.db import connections, transaction

from campus.models import CampusArea, Facility

cloud_host = "dpg-dcbd8aek1f9s73a1s1ag-a.frankfurt-postgres.render.com"
if not cloud_host.endswith(".render.com"):
    raise SystemExit("Enter the full external Render database hostname first.")

cloud_password = getpass("Current Render database password: ")
if not cloud_password:
    raise SystemExit("No password entered. Run the command again.")

cloud_config = deepcopy(connections.databases["default"])
cloud_config.update(
    HOST=cloud_host,
    PORT="5432",
    NAME="campus_accessibility_db",
    USER=input("Current Render database username: ").strip(),
    PASSWORD=cloud_password,
)
cloud_config["OPTIONS"]["sslmode"] = "require"
connections.databases["render_import"] = cloud_config

area_names = [
    "Demo Campus Area",
    "Grangegorman Demo Area",
    "Tallaght Campus Area",
    "Trinity College Dublin",
    "DCU Glasnevin",
    "UCD Belfield",
    "Maynooth University",
]

restaurant_names = [
    "Main Restaurant",
    "GM Hopkins International",
    "Sasta By The River",
]

with transaction.atomic(using="render_import"):
    local_areas = CampusArea.objects.using("default").filter(name__in=area_names)
    area_ids = {}
    for area in local_areas:
        cloud_area, _ = CampusArea.objects.using("render_import").get_or_create(
            name=area.name,
            defaults={"description": area.description, "boundary": area.boundary},
        )
        area_ids[area.pk] = cloud_area.pk

    local_facilities = Facility.objects.using("default").exclude(
        name="Random Library",
    )
    added = 0
    for facility in local_facilities:
        defaults = {}
        for field in Facility._meta.concrete_fields:
            if field.primary_key or field.name in {"name", "category"}:
                continue
            value = getattr(facility, field.attname)
            if field.is_relation and value is not None:
                if field.related_model is not CampusArea or value not in area_ids:
                    raise ValueError(f"Unmapped relation on {facility.name}: {field.name}")
                value = area_ids[value]
            defaults[field.attname] = value

        _, created = Facility.objects.using("render_import").update_or_create(
            name=facility.name,
            category=facility.category,
            defaults=defaults,
        )
        added += int(created)

print(f"Verified {len(area_ids)} campus areas on Render. Added {added} facilities.")