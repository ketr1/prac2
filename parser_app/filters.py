import django_filters

from .models import Article


class ArticleFilter(django_filters.FilterSet):
    posted_from = django_filters.IsoDateTimeFilter(field_name='posted_at', lookup_expr='gte')
    posted_to = django_filters.IsoDateTimeFilter(field_name='posted_at', lookup_expr='lte')

    class Meta:
        model = Article
        fields = {
            'task': ['exact'],
        }
