from django.contrib.gis.db import models


class Facility(models.Model):
    CATEGORY_CHOICES = [
        ("entrance", "Accessible entrance"),
        ("lift", "Lift"),
        ("toilet", "Accessible toilet"),
        ("parking", "Accessible parking"),
        ("other", "Other"),
        ("social", "Social gathering"),
        ("gym", "Gym"),
        ("library", "Library"),
        ("restaurant", "Restaurant"),
        ]

    campus_area = models.ForeignKey("CampusArea", on_delete=models.SET_NULL, null=True, blank=True, related_name="facilities")
    

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    class LibraryType(models.TextChoices):
        CAMPUS = "campus", "Campus library"
        PUBLIC = "public", "Public library"

    library_type = models.CharField(
        max_length=10,
        choices=LibraryType.choices,
        blank=True,
        default="",
    )   
    description = models.TextField(blank=True)
    photo_url = models.URLField(max_length=1000, blank=True)
    location = models.PointField(srid=4326)
    accessibility_notes = models.TextField(blank=True)
    accessibility_source = models.CharField(max_length=200, blank=True)
    accessibility_checked_on = models.DateField(blank=True, null=True)

    step_free_access = models.CharField(max_length=7, choices=[('yes', 'Yes'), ('no', 'No')], default='unknown')

    def __str__(self):
        return self.name

class CampusArea(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    boundary = models.PolygonField(srid=4326)

    def __str__(self):
        return self.name

class CampusPath(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    route = models.LineStringField(srid=4326)

    def __str__(self):
        return self.name

class CrowdReport(models.Model):
    class Status(models.TextChoices):
        EMPTY = "empty", "Empty"
        CROWDED = "crowded", "Crowded"

    facility = models.ForeignKey(
        Facility,
        on_delete=models.CASCADE,
        related_name="crowd_reports",
    )
    status = models.CharField(max_length=10, choices=Status.choices)
    reported_at = models.DateTimeField(auto_now_add=True)

class PlaceRating(models.Model):
    facility = models.ForeignKey(
        Facility,
        on_delete=models.CASCADE,
        related_name="ratings",
    )
    voter_id = models.UUIDField()
    score = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "voter_id"],
                name="unique_place_rating_per_voter",
            ),
            models.CheckConstraint(
                condition=models.Q(score__gte=1, score__lte=5),
                name="place_rating_score_between_1_and_5",
            ),
        ]

class AccessibilityIssueReport(models.Model):
    class IssueType(models.TextChoices):
        LIFT_OUT_OF_SERVICE = "lift_out_of_service", "Lift out of service"
        ENTRANCE_BLOCKED = "entrance_blocked", "Entrance blocked"
        TOILET_UNAVAILABLE = "toilet_unavailable", "Accessible toilet unavailable"
        INCORRECT_DETAILS = "incorrect_details", "Incorrect map information"

    facility = models.ForeignKey(
        Facility,
        on_delete=models.CASCADE,
        related_name="accessibility_issue_reports",
    )
    issue_type = models.CharField(max_length=32, choices=IssueType.choices)
    note = models.CharField(max_length=300, blank=True)
    reported_at = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.facility}: {self.get_issue_type_display()}"