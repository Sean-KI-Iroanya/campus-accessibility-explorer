import math

from rest_framework import serializers

from .models import Facility

# Serializer for validating nearby facility query parameters.
class NearbyFacilityQuerySerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    radius = serializers.FloatField(max_value=50000)
    category = serializers.CharField(required=False, allow_blank=True)

    area_id = serializers.IntegerField(required=False, min_value=1)

    # Optional filter for library type, if the facility is a library.
    library_type = serializers.ChoiceField(
        choices=Facility._meta.get_field("library_type").choices,
        required=False,
    )

    # Optional filter for step-free access, if the facility has this attribute.
    sort = serializers.ChoiceField(
        choices=["distance", "top_rated"],
        default="distance",
    )

    # Optional filter for step-free access, if the facility has this attribute.
    step_free_access = serializers.ChoiceField(
        choices=Facility._meta.get_field("step_free_access").choices,
        required=False,
    )

    # Validate that the category is one of the allowed choices.
    def validate_category(self, value):
        if value and value not in dict(Facility.CATEGORY_CHOICES):
            raise serializers.ValidationError("Choose a valid facility category.")
        return value

    # Validate that the radius is positive and that coordinates are finite.
    def validate(self, attrs):
        if not all(math.isfinite(attrs[key]) for key in ("lat", "lon", "radius")):
            raise serializers.ValidationError("Coordinates and radius must be finite.")
        if attrs["radius"] <= 0:
            raise serializers.ValidationError("Radius must be greater than zero.")
        return attrs
