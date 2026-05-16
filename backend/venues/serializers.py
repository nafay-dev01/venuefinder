from rest_framework import serializers

from .models import SearchJob, Shortlist, Venue


class VenueSerializer(serializers.ModelSerializer):
    is_shortlisted = serializers.SerializerMethodField()

    class Meta:
        model = Venue
        fields = [
            "id",
            "name",
            "city",
            "capacity",
            "price_per_day",
            "description",
            "amenities",
            "created_at",
            "is_shortlisted",
        ]
        read_only_fields = fields

    def get_is_shortlisted(self, obj):
        user = self.context.get("request").user if self.context.get("request") else None
        if not user or not user.is_authenticated:
            return False
        return Shortlist.objects.filter(user=user, venue=obj).exists()


class ShortlistSerializer(serializers.ModelSerializer):
    venue = VenueSerializer(read_only=True)

    class Meta:
        model = Shortlist
        fields = ["id", "venue", "created_at"]
        read_only_fields = fields


class SearchStartSerializer(serializers.Serializer):
    query = serializers.CharField(max_length=1000, trim_whitespace=True)


class SearchJobSerializer(serializers.ModelSerializer):
    job_id = serializers.UUIDField(source="id", read_only=True)

    class Meta:
        model = SearchJob
        fields = ["job_id", "query", "status", "results", "error", "created_at", "updated_at"]
        read_only_fields = fields


class SearchResultVenueSerializer(serializers.Serializer):
    venue = VenueSerializer()
    explanation = serializers.CharField()
