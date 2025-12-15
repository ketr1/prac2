from django.contrib import admin, messages

from .models import Article, ParseTask
from .services.parser import ParserRunner


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'task', 'source', 'posted_at', 'created_at')
    list_select_related = ('task',)
    search_fields = ('title', 'url', 'source')
    list_filter = ('task', 'source', 'posted_at')
    date_hierarchy = 'posted_at'


@admin.register(ParseTask)
class ParseTaskAdmin(admin.ModelAdmin):
    list_display = ('name', 'parser_type', 'depth', 'is_active', 'last_run_at')
    list_filter = ('parser_type', 'is_active')
    search_fields = ('name', 'source_url')
    actions = ['run_parser']

    @admin.action(description='Запустить выбранные задачи парсинга')
    def run_parser(self, request, queryset):
        runner = ParserRunner()
        total_created = 0
        for task in queryset:
            try:
                created = runner.run_task(task)
                total_created += created
            except Exception as exc:  # noqa: BLE001 - provide feedback in admin
                self.message_user(
                    request,
                    f'Ошибка при запуске {task.name}: {exc}',
                    level=messages.ERROR,
                )
        if total_created:
            self.message_user(
                request,
                f'Успешно добавлено {total_created} записей.',
                level=messages.SUCCESS,
            )
        elif queryset.exists():
            self.message_user(
                request,
                'Парсер завершился без новых записей.',
                level=messages.WARNING,
            )

# Register your models here.
