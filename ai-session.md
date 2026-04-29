# AI Session Log

## Інструменти

1. ChatGPT
2. Claude

## Сесія 1 (ChatGPT): Dockerfile для FastAPI

**Промпт:**

```text
Згенеруй multi-stage Dockerfile для FastAPI на Python 3.11.
Вимоги: non-root user, healthcheck, мінімальний production образ.
```

**Що прийнято:**

- multi-stage схема `builder -> production`;
- запуск під non-root користувачем;
- healthcheck через HTTP-запит до `/health`.

**Що відхилено:**

- встановлення зайвих системних пакетів (curl/wget) у production.

## Сесія 2 (Claude): Retry та стабільність Redis у compose

**Промпт:**

```text
Порадь базову docker-compose конфігурацію для FastAPI + Redis
з healthcheck і залежністю app від redis readiness.
```

**Що прийнято:**

- `depends_on: condition: service_healthy`;
- healthcheck для Redis через `redis-cli ping`.

**Що відхилено:**

- перенесення Redis-конфігу в окремий кастомний образ (зайве для цієї роботи).

## Критичний аналіз

AI добре прискорив стартову генерацію Docker/compose, але фінальний варіант довелося спростити і перевірити вручну під конкретні вимоги лабораторної (2 сервіси, ENV, non-root, healthcheck).
