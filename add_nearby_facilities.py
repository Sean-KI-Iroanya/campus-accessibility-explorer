"""Preview or import a small set of OpenStreetMap facilities near six campus areas."""

import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.contrib.gis.geos import Point
from django.db import transaction

from campus.models import CampusArea, Facility


AREA_NAMES = (
    "Grangegorman Demo Area",
    "Tallaght Campus Area",
    "Trinity College Dublin",
    "DCU Glasnevin",
    "UCD Belfield",
    "Maynooth University",
)
SEARCH_RADIUS_METRES = 400
LIMIT_PER_CATEGORY = 2
OVERPASS_URLS = (
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
)
TAG_QUERIES = (
    '["amenity"~"^(restaurant|cafe|community_centre|social_centre|arts_centre|theatre|pharmacy|bicycle_parking)$"]',
    '["leisure"="fitness_centre"]',
    '["club"="student"]',
    '["amenity"="parking"]["capacity:disabled"~"^[1-9][0-9]*$"]',
    '["amenity"="parking_space"]["parking_space"="disabled"]',
    '["amenity"~"^(parking|parking_space)$"]["disabled"="designated"]',
)


def read_areas():
    areas = []
    for name in AREA_NAMES:
        area = CampusArea.objects.filter(name=name).first()
        if area is None and name == "Tallaght Campus Area":
            matches = list(CampusArea.objects.filter(name__icontains="Tallaght")[:2])
            if len(matches) == 1:
                area = matches[0]
        if area is None:
            raise SystemExit(f"No matching campus area: {name}")
        areas.append(area)
    return areas


def projected_boundary(area):
    return area.boundary.transform(2157, clone=True)


def fetch_places(areas):
    places = {}
    for area in areas:
        print(f"Looking up facilities near {area.name}...", flush=True)
        extent = projected_boundary(area).buffer(SEARCH_RADIUS_METRES)
        extent.transform(4326)
        west, south, east, north = extent.extent
        statements = "".join(
            f"nwr{tags}({south},{west},{north},{east});" for tags in TAG_QUERIES
        )
        query = "[out:json][timeout:25];(" + statements + ");out center;"
        for element in request_places(query, area.name):
            places[(element["type"], element["id"])] = element
    return places.values()


def request_places(query, area_name):
    failures = []
    data = urlencode({"data": query}).encode("utf-8")
    for url in OVERPASS_URLS:
        request = Request(
            url,
            data=data,
            headers={"User-Agent": "CampusAccessibilityExplorer coursework import"},
        )
        try:
            with urlopen(request, timeout=40) as response:
                payload = json.load(response)
            if payload.get("remark") or "elements" not in payload:
                raise ValueError(payload.get("remark") or "Missing elements")
            return payload["elements"]
        except (OSError, ValueError) as error:
            failures.append(f"{request.host}: {error}")
    raise SystemExit(f"Could not load {area_name}. " + " | ".join(failures))


def classify(tags, social_category):
    amenity = tags.get("amenity")
    if amenity in {"parking", "parking_space"}:
        return "parking"
    if tags.get("leisure") == "fitness_centre":
        return "gym"
    if amenity in {"community_centre", "social_centre", "arts_centre", "theatre"}:
        return social_category
    if tags.get("club") == "student":
        return social_category
    return {"restaurant": "restaurant", "cafe": "cafe"}.get(amenity, "other")


def select_places(areas, elements, social_category):
    boundaries = [(area, projected_boundary(area)) for area in areas]
    candidates = {area.pk: [] for area in areas}
    for element in elements:
        tags = element.get("tags", {})
        category = classify(tags, social_category)
        name = tags.get("name", "").strip()
        if not name and category != "parking":
            continue
        coords = element.get("center", element)
        if "lon" not in coords or "lat" not in coords:
            continue
        point = Point(coords["lon"], coords["lat"], srid=4326)
        projected_point = point.transform(2157, clone=True)
        for area, boundary in boundaries:
            distance = boundary.distance(projected_point)
            if distance <= SEARCH_RADIUS_METRES:
                candidates[area.pk].append(
                    (distance, name, category, element, point)
                )

    for area in areas:
        counts = {}
        seen = set()
        print(f"\n{area.name}")
        for distance, name, category, element, point in sorted(
            candidates[area.pk], key=lambda item: (item[0], item[1])
        ):
            osm_type, osm_id = element["type"], element["id"]
            if not name:
                name = f"Designated accessible parking ({osm_type} {osm_id})"
            name = name[:Facility._meta.get_field("name").max_length]
            key = (name.casefold(), category)
            if key in seen or counts.get(category, 0) >= LIMIT_PER_CATEGORY:
                continue
            seen.add(key)
            counts[category] = counts.get(category, 0) + 1
            location = "inside area" if distance == 0 else f"{distance:.0f} m outside area"
            print(f"  {category}: {name} ({location})")
            yield area, name, category, point, osm_type, osm_id, distance == 0
        expected = {"restaurant", "gym", social_category, "parking"}
        missing = sorted(expected - counts.keys())
        if missing:
            print(f"  No matching map records nearby for: {', '.join(missing)}")


def main():
    categories = dict(Facility.CATEGORY_CHOICES)
    social_category = "social" if "social" in categories else "club"
    areas = read_areas()
    selections = list(select_places(areas, fetch_places(areas), social_category))
    if os.environ.get("CAMPUS_FACILITIES_APPLY") != "1":
        print("\nPreview only. No database changes.")
        return
    unsupported = sorted({item[2] for item in selections} - categories.keys())
    if unsupported:
        raise SystemExit(f"Add these Facility category choices first: {', '.join(unsupported)}")

    has_area_field = any(field.name == "campus_area" for field in Facility._meta.fields)
    created = 0
    with transaction.atomic():
        for area, name, category, point, osm_type, osm_id, inside in selections:
            source = f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            defaults = {
                "location": point,
                "description": (
                    f"Map data © OpenStreetMap contributors. {source}\n"
                    "Check opening, access and accessibility with the venue."
                ),
            }
            if has_area_field and inside:
                defaults["campus_area"] = area
            _, added = Facility.objects.get_or_create(
                name=name, category=category, defaults=defaults
            )
            created += int(added)
    print(f"\nAdded {created} facilities.")


main()
