from rest_framework.pagination import PageNumberPagination


class AnalysisPagination(PageNumberPagination):
    """
    Analysis pagination serializer.
    """

    page_size_query_param = "page_size"
    max_page_size = 50
