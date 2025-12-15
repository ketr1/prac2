from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Type
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from django.db import transaction
from django.utils import timezone

from parser_app.models import Article, ParseTask

logger = logging.getLogger(__name__)


class ParserError(Exception):
    """Raised when parser execution fails."""


class BaseParser:
    """Base class for all parsers."""

    def __init__(self, task: ParseTask):
        self.task = task
        self.session = requests.Session()
        self.session.headers.update(
            {
                'User-Agent': (
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/122.0.0.0 Safari/537.36'
                )
            }
        )

    def fetch(self, url: str) -> str:
        try:
            response = self.session.get(url, timeout=20)
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:  # noqa: BLE001 - log error
            logger.error('Error fetching %s: %s', url, exc)
            raise ParserError(f'Не удалось загрузить {url}') from exc

    def parse(self) -> int:
        """Run parser logic and return number of stored objects."""
        raise NotImplementedError


class HackerNewsParser(BaseParser):
    base_url = 'https://news.ycombinator.com/'

    def parse(self) -> int:
        created_total = 0
        depth = max(1, self.task.depth or 1)
        for page in range(1, depth + 1):
            page_url = self._resolve_page_url(page)
            html = self.fetch(page_url)
            created_total += self._persist_records(html)
            time.sleep(1)  # respect remote server
        return created_total

    def _resolve_page_url(self, page: int) -> str:
        base = self.task.source_url or self.base_url
        if page <= 1:
            return base
        separator = '&' if '?' in base else '?'
        return f'{base}{separator}p={page}'

    def _persist_records(self, html: str) -> int:
        soup = BeautifulSoup(html, 'html.parser')
        created = 0
        for article_row in soup.select('tr.athing'):
            meta_row = article_row.find_next_sibling('tr')
            if not meta_row:
                continue

            link = article_row.select_one('.titleline a')
            if not link:
                continue

            title = link.text.strip()
            href = link.get('href') or ''
            article_url = urljoin(self.base_url, href)

            rank_tag = article_row.select_one('.rank')
            rank = None
            if rank_tag and rank_tag.text.strip().rstrip('.').isdigit():
                rank = int(rank_tag.text.strip().rstrip('.'))

            posted_at = self._parse_posted_at(meta_row)
            source = self._extract_source(article_url)

            with transaction.atomic():
                _, created_flag = Article.objects.update_or_create(
                    task=self.task,
                    url=article_url,
                    defaults={
                        'title': title,
                        'source': source,
                        'rank': rank,
                        'posted_at': posted_at,
                    },
                )
            if created_flag:
                created += 1
        return created

    def _parse_posted_at(self, meta_row) -> datetime | None:
        age_tag = meta_row.select_one('span.age')
        if not age_tag:
            return None
        timestamp = age_tag.get('title')
        if not timestamp:
            return None
        try:
            parsed = datetime.fromisoformat(timestamp)
        except ValueError:
            return None
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, timezone=timezone.utc)
        return parsed

    def _extract_source(self, url: str) -> str:
        parsed = urlparse(url)
        return parsed.netloc or 'news.ycombinator.com'


@dataclass
class ParserRunner:
    """Utility that maps tasks to parser implementations."""

    parser_factories: Dict[str, Type[BaseParser]] | None = None

    def __post_init__(self):
        if self.parser_factories is None:
            self.parser_factories = {
                ParseTask.ParserTypes.HACKER_NEWS: HackerNewsParser,
            }

    def run_task(self, task: ParseTask) -> int:
        parser_cls = self.parser_factories.get(task.parser_type)
        if not parser_cls:
            raise ParserError(f'Неизвестный тип парсера: {task.parser_type}')

        parser = parser_cls(task)
        created = parser.parse()

        task.last_run_at = timezone.now()
        task.save(update_fields=['last_run_at'])
        return created
