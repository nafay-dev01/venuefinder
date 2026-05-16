from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import VenueFilter
from .models import SearchJob, Shortlist, ShortlistSummary, Venue
from .serializers import SearchStartSerializer, ShortlistSerializer, VenueSerializer
from .tasks import generate_shortlist_summary, run_ai_venue_search


class ApiRootView(APIView):
    def get(self, request):
        return Response(
            {
                "health": "/api/health/",
                "venues": "/api/venues/",
                "shortlist": "/api/shortlist/",
                "auth_token": "/api/auth/token/",
                "ai_search_start": "/api/venues/search/",
                "ai_search_status": "/api/venues/search/{job_id}/",
            }
        )


class VenueListView(generics.ListAPIView):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer
    filterset_class = VenueFilter


class VenueDetailView(generics.RetrieveAPIView):
    queryset = Venue.objects.all()
    serializer_class = VenueSerializer


class VenueSearchStartView(APIView):
    def post(self, request):
        serializer = SearchStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user if request.user.is_authenticated else None
        search_job = SearchJob.objects.create(
            user=user,
            query=serializer.validated_data["query"],
        )
        run_ai_venue_search.delay(str(search_job.id))

        return Response(
            {"job_id": str(search_job.id)},
            status=status.HTTP_202_ACCEPTED,
        )


class VenueSearchStatusView(APIView):
    def get(self, request, job_id):
        search_job = get_object_or_404(SearchJob, id=job_id)

        if search_job.status == SearchJob.Status.PENDING:
            return Response({"status": SearchJob.Status.PENDING})

        if search_job.status == SearchJob.Status.FAILED:
            return Response(
                {
                    "status": SearchJob.Status.FAILED,
                    "error": search_job.error or "AI search failed. Please try again.",
                }
            )

        return Response(
            {
                "status": SearchJob.Status.COMPLETE,
                "results": self._serialize_results(search_job.results, request),
            }
        )

    def _serialize_results(self, results, request):
        serialized_results = []
        for result in results or []:
            if "venue" in result:
                serialized_results.append(result)
                continue

            venue_id = result.get("venue_id")
            if not venue_id:
                continue

            try:
                venue = Venue.objects.get(id=venue_id)
            except Venue.DoesNotExist:
                continue

            serialized_results.append(
                {
                    "venue": VenueSerializer(venue, context={"request": request}).data,
                    "explanation": result.get("explanation", ""),
                }
            )
        return serialized_results


class VenueShortlistView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        venue = get_object_or_404(Venue, pk=pk)
        try:
            shortlist_item, created = Shortlist.objects.get_or_create(
                user=request.user,
                venue=venue,
            )
        except IntegrityError:
            shortlist_item = Shortlist.objects.get(user=request.user, venue=venue)
            created = False

        serializer = ShortlistSerializer(shortlist_item, context={"request": request})
        if created:
            self._enqueue_summary_if_threshold_reached(request.user)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        venue = get_object_or_404(Venue, pk=pk)
        deleted_count, _ = Shortlist.objects.filter(
            user=request.user,
            venue=venue,
        ).delete()
        if deleted_count == 0:
            return Response(
                {"detail": "Venue is not in your shortlist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _enqueue_summary_if_threshold_reached(self, user):
        shortlist_count = Shortlist.objects.filter(user=user).count()
        if shortlist_count < 3:
            return

        _, created = ShortlistSummary.objects.get_or_create(user=user)
        if created:
            generate_shortlist_summary.delay(user.id)


class ShortlistListView(generics.ListAPIView):
    serializer_class = ShortlistSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Shortlist.objects.filter(user=self.request.user)
            .select_related("venue")
            .order_by("-created_at")
        )
