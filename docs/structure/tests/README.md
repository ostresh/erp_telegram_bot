# Тесты

В `main` исходников автоматических тестов пока нет. В `feat/api` тесты на pytest находятся в `tests/api/`.

| Путь внутри `tests/api/` | Что проверяется |
| --- | --- |
| `test_config.py` | Валидация настроек API и конфигурации аутентификации. |
| `dependencies/test_auth.py` | Проверка Bearer-токенов и ответы `401`. |
| `exceptions/test_db.py` | Ответы `500` и `503` при ошибках PostgreSQL и Redis. |
| `middleware/rate_limiting/test_rate_limiting.py` | Лимиты по IP и токену, ответы `429`, заголовки лимитов и поведение при сбоях Redis. |
| `v1/games/test_get_games.py` | Авторизация при получении списка игр и ответы со списком или без записей. |
| `v1/system/test_health.py` | Проверки liveness и readiness, включая недоступность PostgreSQL и Redis. |

Общие фикстуры лежат в `tests/api/conftest.py`. Там находятся асинхронный HTTP-клиент для вызова FastAPI напрямую через ASGI, заголовки авторизации, подмены Redis и `UnitOfWork`, а также переопределение конфигурации. Фикстура `no_api_env` для очистки настроек окружения объявлена в `test_config.py`.
