import django_filters
from django import forms

from .models import Venue


class VenueFilterForm(forms.Form):
    def clean(self):
        cleaned_data = super().clean()
        min_capacity = cleaned_data.get("min_capacity")
        max_capacity = cleaned_data.get("max_capacity")

        if (
            min_capacity is not None
            and max_capacity is not None
            and min_capacity > max_capacity
        ):
            raise forms.ValidationError(
                "min_capacity must be less than or equal to max_capacity."
            )

        return cleaned_data


class VenueFilter(django_filters.FilterSet):
    city = django_filters.CharFilter(field_name="city", lookup_expr="iexact")
    min_capacity = django_filters.NumberFilter(
        field_name="capacity",
        lookup_expr="gte",
        min_value=0,
    )
    max_capacity = django_filters.NumberFilter(
        field_name="capacity",
        lookup_expr="lte",
        min_value=0,
    )
    max_price = django_filters.NumberFilter(
        field_name="price_per_day",
        lookup_expr="lte",
        min_value=0,
    )

    class Meta:
        model = Venue
        form = VenueFilterForm
        fields = ["city", "min_capacity", "max_capacity", "max_price"]
