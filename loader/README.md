# loader

Go-сервис для периодического сбора русскоязычных витуберов и их зрителей (чатеров) с Twitch GraphQL API в SQLite.

## Логика работы

1. Создаёт таблицы `users` и `viewers` в `./database.db` (`database.go`).
2. Загружает активные стримы с тегом `Vtuber`, языком `RU`, сортировкой `RECENT` (по 30 на страницу, `vtubers_page.go`).
3. Добавляет в `users` стримеров с `followers.totalCount > 500` (`MinFollowers`).
4. Для каждого стрима загружает чатеров (`stream_viewers.go`) и записывает их в `viewers` с временной меткой.
5. Ждёт 5 минут (`SleepWait`) и повторяет цикл.

## Файлы

| Файл | Назначение |
| --- | --- |
| `loader.go` | `main()`, цикл сбора, запись в SQLite |
| `gql.go` | GraphQL-запросы (`VtubersPageQuery`, `UserQuery`, `ViewersPageQuery`) |
| `data.go` | Структуры ответов API |
| `database.go` | Инициализация SQLite-схемы |
| `vtubers_page.go` | Постраничная загрузка стримов и фильтрация по фолловерам |
| `stream_viewers.go` | Загрузка и накопление списка зрителей стрима |
| `util.go` | HTTP-клиент с ретраями (`MaxRetries = 5`, `RetryWait = 3s`) |
| `main.ipynb` | Интерактивные примеры GraphQL-запросов |
| `data.txt` | Сохранённая выгрузка (справочно, кодом не используется) |
| `Dockerfile`, `docker-compose.yml` | Сборка и запуск в контейнере |

## Схема SQLite

```sql
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(20) NOT NULL PRIMARY KEY,
    viewersCount INTEGER NOT NULL,
    login VARCHAR(20) NOT NULL,
    followersCount INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS viewers (
    login VARCHAR(20) NOT NULL,
    streamerId VARCHAR(20) NOT NULL,
    time VARCHAR(20) NOT NULL
);
```

## Запуск

Требуется Go 1.25.5 и компилятор C (CGO) для `github.com/mattn/go-sqlite3`.

```bash
cd loader
go mod download
CGO_ENABLED=1 go run .
```

Через Docker Compose (файл `database.db` монтируется в контейнер):

```bash
cd loader
docker compose up --build -d
```

## Ограничения

- `database.db` может достигать гигабайт; в `.gitignore` он исключён.
- GraphQL API Twitch неофициальный, возможны блокировки и rate limit; запросы повторяются до 5 раз.
