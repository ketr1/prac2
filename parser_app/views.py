from django.views.generic import DetailView, ListView

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets

from .filters import ArticleFilter
from .models import Article
from .serializers import ArticleSerializer


class ArticleListView(ListView):
    template_name = 'parser_app/article_list.html'
    context_object_name = 'articles'
    model = Article

    def get_queryset(self):
        return (
            Article.objects.select_related('task')
            .order_by('-posted_at', '-created_at')[:10]
        )


class ArticleDetailView(DetailView):
    template_name = 'parser_app/article_detail.html'
    model = Article
    context_object_name = 'article'


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API for parsed articles."""

    queryset = Article.objects.select_related('task').all()
    serializer_class = ArticleSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = ArticleFilter
    search_fields = ['title', 'source']
    ordering_fields = ['posted_at', 'created_at', 'rank']
    ordering = ['-posted_at', '-created_at']
