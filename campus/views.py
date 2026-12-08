import json
import math

from datetime import timedelta

from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from .models import CrowdReport
from .models import AccessibilityIssueReport

from uuid import uuid4
from django.db.models import Avg, Count, Q
from .models import PlaceRating

from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from .models import Facility, CampusArea, CampusPath
from .serializers import NearbyFacilityQuerySerializer

from django.contrib.staticfiles import finders
from django.http import FileResponse, Http404


def map_page(request):
    return render(request, 'campus/map.html')

@require_http_methods(["GET", "HEAD"])
def pwa_asset(request, filename):
    content_types = {
        "manifest.webmanifest": "application/manifest+json",
        "icon-192.png": "image/png",
        "icon-512.png": "image/png",
    }

    content_type = content_types.get(filename)
    if content_type is None:
        raise Http404

    asset_path = finders.find(f"campus/pwa/{filename}")
    if asset_path is None:
        raise Http404

    return FileResponse(open(asset_path, "rb"), content_type=content_type)


@api_view(["GET"])
@renderer_classes([JSONRenderer])
def facility_list(request):
    
    facilities = Facility.objects.all()
    category = request.GET.get("category", "").strip()
    name_query = request.GET.get("q", "").strip()

    if category:
        if category not in dict(Facility.CATEGORY_CHOICES):
            return JsonResponse({"error": "Choose a valid facility category."}, status=400)
        facilities = facilities.filter(category=category)

    if name_query:
        facilities = facilities.filter(name__icontains=name_query)

    if category or name_query:
        facilities = facilities.order_by("name", "pk")
    features = []

    for facility in facilities:
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                # GeoJSON uses longitude first, then latitude.
                'coordinates': [facility.location.x, facility.location.y],
            },
            'properties': {
                'id': facility.id,
                'name': facility.name,
                'category': facility.get_category_display(),
                'step_free_access': facility.get_step_free_access_display(),
                'description': facility.description,
                'accessibility_notes': facility.accessibility_notes,
                'accessibility_source': facility.accessibility_source,
                'accessibility_checked_on': facility.accessibility_checked_on,
                'photo_url': facility.photo_url,
            },
        })

    return JsonResponse({
        'type': 'FeatureCollection',
        'features': features,
    })

def facilities_for_campus(area):
    return Q(campus_area=area) | Q(
        campus_area__isnull=True,
        location__coveredby=area.boundary,
    )


@api_view(["GET"])
@renderer_classes([JSONRenderer])
def nearby_facilities(request):
    query = NearbyFacilityQuerySerializer(data=request.query_params)
    if not query.is_valid():
        message = "Provide valid lat, lon and radius values."
        if set(query.errors) == {"category"}:
            message = "Choose a valid facility category."
        return Response({"error": message}, status=400)

    params = query.validated_data
    # GeoDjango points take longitude first.
    centre = Point(params["lon"], params["lat"], srid=4326)
    category = params.get("category", "")
    facilities = Facility.objects.filter(
        location__distance_lte=(centre, D(m=params["radius"]))
    )

    if category:
        facilities = facilities.filter(category=category)

    name_query = request.query_params.get("q", "").strip()
    if name_query:
        facilities = facilities.filter(name__icontains=name_query)

    area_id = params.get("area_id")
    if area_id is not None:
        area = CampusArea.objects.filter(pk=area_id).first()
        if area is None:
            return Response({"error": "Campus area not found."}, status=404)

        facilities = facilities.filter(facilities_for_campus(area))

    access = params.get("step_free_access")
    if access is not None:
        facilities = facilities.filter(step_free_access=access)

    library_type = params.get("library_type")
    if library_type is not None:
        facilities = facilities.filter(library_type=library_type)


    facilities = facilities.annotate(
        distance=Distance("location", centre)
    ).order_by("distance")

    if params["sort"] == "top_rated":
        facilities = (
            facilities.annotate(
                average_rating=Avg("ratings__score"),
                rating_count=Count("ratings"),
            )
            .filter(rating_count__gt=0)
            .order_by("-average_rating", "-rating_count", "distance", "pk")
        )

    features = []

    for facility in facilities:
        feature ={
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [facility.location.x, facility.location.y],
            },
            'properties': {
                'id': facility.id,
                'name': facility.name,
                'category': facility.get_category_display(),
                'step_free_access': facility.get_step_free_access_display(),
                'description': facility.description,
                'distance_metres': round(facility.distance.m),
                'accessibility_notes': facility.accessibility_notes,
                'accessibility_source': facility.accessibility_source,
                'accessibility_checked_on': facility.accessibility_checked_on,
                'photo_url': facility.photo_url,
            },
        }

        if params["sort"] == "top_rated":
            feature["properties"]["average_rating"] = round(facility.average_rating, 1)
            feature["properties"]["rating_count"] = facility.rating_count

        features.append(feature)

    return Response({
        'type': 'FeatureCollection',
        'features': features,
    })

@api_view(["GET"])
@renderer_classes([JSONRenderer])
def facilities_in_area(request, area_id):
    try:
        area = CampusArea.objects.get(pk=area_id)
    except CampusArea.DoesNotExist:
        return JsonResponse(
            {'error': 'Campus area not found.'},
            status=404,
        )

    facilities = Facility.objects.filter(facilities_for_campus(area))

    # Filter by category if provided in the query parameters.
    category = request.GET.get("category", "")
    if category:
        valid_categories = dict(Facility.CATEGORY_CHOICES)
        if category not in valid_categories:
            return JsonResponse({"error": "Choose a valid facility category."}, status=400)

        facilities = facilities.filter(category=category)

    # Filter by name if provided in the query parameters.
    name_query = request.GET.get("q", "").strip()
    if name_query:
        facilities = facilities.filter(name__icontains=name_query)

    features = []

    for facility in facilities:
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [
                    facility.location.x,
                    facility.location.y,
                ],
            },
            'properties': {
                'id': facility.id,
                'name': facility.name,
                'category': facility.get_category_display(),
                'step_free_access': facility.get_step_free_access_display(),
                'description': facility.description,
                'accessibility_notes': facility.accessibility_notes,
                'accessibility_source': facility.accessibility_source,
                'accessibility_checked_on': facility.accessibility_checked_on,
                'library_type': facility.get_library_type_display(),
                'photo_url': facility.photo_url,
            },
        })

    return JsonResponse({
        'type': 'FeatureCollection',
        'area': area.name,
        'features': features,
    })

@api_view(["GET"])
@renderer_classes([JSONRenderer])
def area_list(request):
    features = []

    for area in CampusArea.objects.all():
        features.append({
            'type': 'Feature',
            'geometry': json.loads(area.boundary.geojson),
            'properties': {
                'id': area.id,
                'name': area.name,
                'description': area.description,
            },
        })

    return JsonResponse({
        'type': 'FeatureCollection',
        'features': features,
    })

@api_view(["GET"])
@renderer_classes([JSONRenderer])
def paths_in_area(request, area_id):
    try:
        area = CampusArea.objects.get(pk=area_id)
    except CampusArea.DoesNotExist:
        return JsonResponse(
            {'error': 'Campus area not found.'},
            status=404,
        )

    paths = CampusPath.objects.filter(
        route__intersects=area.boundary
    )

    features = []

    for path in paths:
        features.append({
            'type': 'Feature',
            'geometry': json.loads(path.route.geojson),
            'properties': {
                'id': path.id,
                'name': path.name,
                'description': path.description,
            },
        })

    return JsonResponse({
        'type': 'FeatureCollection',
        'area': area.name,
        'features': features,
    })

def validate_facility_data(data):
    """Validate JSON input and return cleaned facility values."""
    if not isinstance(data, dict):
        raise ValueError('The request must contain a JSON object.')

    name = data.get('name')
    category = data.get('category')
    description = data.get('description', '')
    longitude = data.get('longitude')
    latitude = data.get('latitude')

    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise ValueError('Name is required and must be 100 characters or less.')

    valid_categories = {value for value, _ in Facility.CATEGORY_CHOICES}

    if category not in valid_categories:
        raise ValueError('Choose a valid facility category.')

    if not isinstance(description, str):
        raise ValueError('Description must be text.')

    if isinstance(longitude, bool) or isinstance(latitude, bool):
        raise ValueError('Coordinates must be numbers.')

    try:
        longitude = float(longitude)
        latitude = float(latitude)
    except (TypeError, ValueError):
        raise ValueError('Longitude and latitude must be numbers.')

    if not math.isfinite(longitude) or not math.isfinite(latitude):
        raise ValueError('Coordinates must be finite numbers.')

    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise ValueError('Coordinates are outside the valid range.')

    return {
        'name': name.strip(),
        'category': category,
        'description': description,
        'location': Point(longitude, latitude, srid=4326),
    }


def read_json_body(request):
    try:
        return json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('Request body must contain valid JSON.')


def facility_response(facility):
    return {
        'id': facility.id,
        'name': facility.name,
        'category': facility.category,
        'description': facility.description,
        'longitude': facility.location.x,
        'latitude': facility.location.y,
    }


@require_http_methods(['POST'])
def create_facility(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({'error': 'Staff login required.'}, status=403)

    try:
        data = read_json_body(request)
        values = validate_facility_data(data)
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    facility = Facility.objects.create(**values)

    return JsonResponse(facility_response(facility), status=201)


@require_http_methods(['GET', 'PUT', 'DELETE'])
def facility_detail(request, facility_id):
    try:
        facility = Facility.objects.get(pk=facility_id)
    except Facility.DoesNotExist:
        return JsonResponse({'error': 'Facility not found.'}, status=404)

    if request.method == 'GET':
        return JsonResponse(facility_response(facility))

    if not request.user.is_authenticated or not request.user.is_staff:
        return JsonResponse({'error': 'Staff login required.'}, status=403)

    if request.method == 'DELETE':
        facility.delete()
        return JsonResponse({'message': 'Facility deleted.'})

    try:
        data = read_json_body(request)
        values = validate_facility_data(data)
    except ValueError as error:
        return JsonResponse({'error': str(error)}, status=400)

    for field, value in values.items():
        setattr(facility, field, value)

    facility.save()

    return JsonResponse(facility_response(facility))

@require_http_methods(["GET", "POST"])
def create_crowd_report(request, facility_id):
    facility = Facility.objects.filter(pk=facility_id).first()
    if facility is None:
        return JsonResponse({"error": "Facility not found."}, status=404)

    if request.method == "GET":
        cutoff = timezone.now() - timedelta(hours=1)
        report = (
            facility.crowd_reports.filter(reported_at__gte=cutoff)
            .order_by("-reported_at", "-pk")
            .first()
        )

        if report is None:
            return JsonResponse({"status": None, "reported_at": None})

        return JsonResponse({
            "status": report.get_status_display(),
            "reported_at": report.reported_at.isoformat(),
        })

    status = request.POST.get("status")
    if status not in CrowdReport.Status.values:
        return JsonResponse({"error": "Choose Empty or Crowded."}, status=400)

    report = CrowdReport.objects.create(facility=facility, status=status)
    return JsonResponse({"status": report.get_status_display()}, status=201)

@require_http_methods(["POST"])
def create_accessibility_issue(request, facility_id):
    issue_type = request.POST.get("issue_type", "")
    note = request.POST.get("note", "").strip()

    if issue_type not in AccessibilityIssueReport.IssueType.values:
        return JsonResponse({"error": "Choose an accessibility issue."}, status=400)

    if len(note) > 300:
        return JsonResponse({"error": "Keep your note to 300 characters."}, status=400)

    facility = Facility.objects.filter(pk=facility_id).first()
    if facility is None:
        return JsonResponse({"error": "Facility not found."}, status=404)

    AccessibilityIssueReport.objects.create(
        facility=facility,
        issue_type=issue_type,
        note=note,
    )
    return JsonResponse({"message": "Report submitted for review."}, status=201)

@require_http_methods(["GET"])
def demo_eircode_lookup(request):
    eircode = "".join(request.GET.get("eircode", "").upper().split())

    locations = {
        "D24FKT9": {"lat": 53.29108, "lon": -6.36564},
        "D24TNP8": {"lat": 53.28825, "lon": -6.37358},
    }

    location = locations.get(eircode)
    if location is None:
        return JsonResponse(
            {"error": "Try a demo Eircode: D24 FKT9 or D24 TNP8."},
            status=404,
        )

    return JsonResponse(location)

@require_http_methods(["GET", "POST"])
def place_ratings(request, facility_id):
    if not Facility.objects.filter(pk=facility_id).exists():
        return JsonResponse({"error": "Place not found."}, status=404)

    if request.method == "POST":
        score = request.POST.get("score")
        if score not in {"1", "2", "3", "4", "5"}:
            return JsonResponse({"error": "Choose a rating from 1 to 5."}, status=400)

        voter_id = request.session.get("rating_voter_id")
        if voter_id is None:
            voter_id = str(uuid4())
            request.session["rating_voter_id"] = voter_id

        PlaceRating.objects.update_or_create(
            facility_id=facility_id,
            voter_id=voter_id,
            defaults={"score": int(score)},
        )

    summary = PlaceRating.objects.filter(facility_id=facility_id).aggregate(
        average=Avg("score"),
        count=Count("id"),
    )
    return JsonResponse(summary)