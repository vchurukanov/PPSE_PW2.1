# Практична робота 2 (Частина 1), Варіант 2: Сервіс скорочення URL

## Структура

```text
lab-02-part-1/
├── app/
│   └── main.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .dockerignore
├── .env.example
├── ai-session.md
└── README.md
```

## Реалізовані API endpoints

1. `POST /shorten` — приймає URL, повертає короткий код.
2. `GET /{short_code}` — редірект `301` на оригінальний URL.
3. `GET /stats/{short_code}` — повертає кількість переходів.
4. `GET /health` — healthcheck endpoint.

## Відповідність технічним вимогам

- Multi-stage Dockerfile: `builder` + `production`.
- Non-root user: контейнер запускається від `app`.
- Healthcheck: є в Dockerfile і docker-compose.
- docker-compose: 2 сервіси (`app`, `redis`).
- `.env`-підхід: TTL і пароль Redis через ENV.
- `.dockerignore`: виключає `node_modules`, `dist`, `.git`, `*.log`, тести.

## Підготовка

```bash
cd labs/lab-02-part-1
copy .env.example .env
```

(Або створити `.env` вручну на основі `.env.example`.)

## Збірка образу

```bash
docker build -t url-shortener:local .
```

## Запуск через docker compose

```bash
docker compose up --build
```

## Приклади запитів

### 1) Створити коротке посилання

```bash
curl -X POST http://localhost:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

Приклад відповіді:

```json
{
  "short_code": "aB12cD",
  "url": "https://example.com/"
}
```

### 2) Отримати статистику

```bash
curl http://localhost:8000/stats/aB12cD
```

### 3) Перевірити health

```bash
curl http://localhost:8000/health
```

## Нотатки

- Короткий код: 6 символів, alphanumeric.
- TTL коротких URL задається через `SHORT_URL_TTL_SECONDS`.
- Пароль Redis задається через `REDIS_PASSWORD`.
