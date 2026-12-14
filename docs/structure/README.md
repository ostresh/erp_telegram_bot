# Структура проекта

Карта исходного кода, тестов и развёртывания ERP-системы. Telegram-бот служит клиентом для быстрого учёта. HTTP API развивается как основной универсальный интерфейс системы.

## Основные области

| Область | Где искать | За что отвечает |
| --- | --- | --- |
| [Core](core/README.md) | [`src/app/core/`](../../src/app/core/) | Сервисы учёта, DTO, работа с БД и миграциями, фоновые задачи и формирование отчётов. |
| [Interfaces](interfaces/README.md) | [`src/app/interfaces/`](../../src/app/interfaces/) | Входные точки для клиентов системы. В `main` работает Telegram-интерфейс в `bot/`. HTTP API в `api/` находится в ветке `feat/api`. |
| Integrations | [`src/app/integrations/`](../../src/app/integrations/) | Место для интеграций с внешними системами. В `main` есть заготовка `gtable/`. |
| [Tests](tests/README.md) | `tests/` в корне проекта | Автоматические тесты. В `main` исходники тестов отсутствуют. Тесты API находятся в `tests/api/` в ветке `feat/api`. |
| [Docker](docker/README.md) | `Dockerfile`, `.dockerignore` и Compose-файлы в корне проекта | Сборка образа, состав сервисов и конфигурация локального и продового запуска. |

CLI проекта находится в [`src/manage.py`](../../src/manage.py), конфигурация приложения — в [`src/config.py`](../../src/config.py), шаблон переменных окружения — в [`.env.example`](../../.env.example).
