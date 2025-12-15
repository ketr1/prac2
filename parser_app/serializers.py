from rest_framework import serializers

from .models import Article


class ArticleSerializer(serializers.ModelSerializer):
    task_name = serializers.CharField(source='task.name', read_only=True)

    class Meta:
        model = Article
        fields = [
            'id',
            'title',
            'url',
            'source',
            'rank',
            'posted_at',
            'created_at',
            'task',
            'task_name',
        ]
