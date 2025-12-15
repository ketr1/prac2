from django.core.management.base import BaseCommand, CommandError

from parser_app.models import ParseTask
from parser_app.services.parser import ParserError, ParserRunner


class Command(BaseCommand):
    help = 'Запускает задачи парсинга и сохраняет данные в БД.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task-id',
            type=int,
            action='append',
            dest='task_ids',
            help='ID задачи парсинга (можно указать несколько раз)',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Запустить все активные задачи (по умолчанию запускаются активные)',
        )

    def handle(self, *args, **options):
        queryset = ParseTask.objects.filter(is_active=True)
        task_ids = options.get('task_ids')

        if task_ids:
            queryset = queryset.filter(id__in=task_ids)
            if not queryset.exists():
                raise CommandError('Не найдены задачи с указанными ID.')
        elif not options.get('all'):
            self.stdout.write(self.style.WARNING('Запускаю все активные задачи.'))

        if not queryset.exists():
            self.stdout.write(self.style.WARNING('Нет задач для запуска.'))
            return

        runner = ParserRunner()
        for task in queryset:
            self.stdout.write(f'Задача "{task.name}"...')
            try:
                created = runner.run_task(task)
            except ParserError as exc:
                self.stderr.write(self.style.ERROR(f'Ошибка: {exc}'))
                continue
            self.stdout.write(self.style.SUCCESS(f'Добавлено новых записей: {created}'))
