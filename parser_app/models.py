from django.db import models
from django.utils import timezone


class ParseTask(models.Model):
    """Configuration describing how a parser should collect data."""

    class ParserTypes(models.TextChoices):
        HACKER_NEWS = 'hacker_news', 'Hacker News'

    name = models.CharField(max_length=255)
    parser_type = models.CharField(
        max_length=64,
        choices=ParserTypes.choices,
        default=ParserTypes.HACKER_NEWS,
    )
    source_url = models.URLField(help_text='Starting point for the parser')
    depth = models.PositiveIntegerField(
        default=1,
        help_text='How many pages the parser should process per run',
    )
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Article(models.Model):
    """Parsed news article stored in the database."""

    task = models.ForeignKey(
        ParseTask,
        on_delete=models.CASCADE,
        related_name='articles',
    )
    title = models.CharField(max_length=500)
    url = models.URLField()
    source = models.CharField(max_length=255, default='news.ycombinator.com')
    rank = models.PositiveIntegerField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-posted_at', '-created_at']
        unique_together = ('task', 'url')

    def __str__(self) -> str:
        return self.title

    @property
    def posted_at_local(self):
        if self.posted_at:
            return timezone.localtime(self.posted_at)
        return None

# Create your models here.
