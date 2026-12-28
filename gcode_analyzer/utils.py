from django.core.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination


class AnalysisPagination(PageNumberPagination):
    """
    Analysis pagination serializer.
    """

    page_size_query_param = "page_size"
    max_page_size = 50


def validate_positive_value(value):
    """
    Validates positive decimal.
    """

    if value <= 0.01:
        raise ValidationError(
            "Value must be greater than or equal to zero"
        )
