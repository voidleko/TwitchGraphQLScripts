# Документация TwitchGraphQLScripts

Репозиторий содержит набор скриптов и сервисов для работы с внутренним GraphQL API Twitch (`https://gql.twitch.tv/gql`), а также инструменты аналитики аудитории стримеров и витуберов.

## Содержание

- [Обзор репозитория](#обзор-репозитория)
- [Структура проекта](#структура-проекта)
- [Общие сведения о GraphQL API](#общие-сведения-о-graphql-api)
- [Python-утилиты (`Vtubers/util/`)](#python-утилиты-vtubersutil)
- [Ноутбуки аналитики (`Twitch/`, `Vtubers/`, `EyeAnalytics/`)](#ноутбуки-аналитики)
- [Сервис `Eye` (Go)](#сервис-eye-go)
- [Данные и кэши](#данные-и-кэши)
- [Требования и окружение](#требования-и-окружение)
- [Известные особенности](#известные-особенности)
- [Дополнительная документация](#дополнительная-документация)

## Обзор репозитория

Проект состоит из нескольких независимых частей:

| Компонент | Язык | Назначение |
| --- | --- | --- |
| `Vtubers/util/` | Python | Библиотека для запросов к Twitch GraphQL: фолловеры, подписки, данные пользователя |
| `Twitch/` | Jupyter | Примеры аналитики фолловеров и пользователей |
| `Vtubers/` | Python/Jupyter | Анализ аудитории русскоязычных витуберов: уникальность, кластеризация, графики |
| `Eye/` | Go + PostgreSQL + Redis | Сервис периодического сбора стримов и зрителей с сохранением в БД и кэшированием пользователей |
| `EyeAnalytics/` | Jupyter | Аналитика данных, собранных сервисом `Eye`, и кластеризация стримеров |

## Структура проекта

```text
.
├── DOCUMENTATION.md          # этот файл
├── README.md                 # краткое описание (EN)
├── RU_README.md              # краткое описание (RU)
├── LICENSE
├── Twitch/                   # ноутбуки по аналитике Twitch
├── Vtubers/                  # аналитика витуберов
│   ├── vtube_analytics.ipynb # основной ноутбук анализа
│   ├── data/                 # списки витуберов и кэш данных
│   ├── Graphics/             # сохранённые HTML-графики
│   └── util/                 # Python-клиент Twitch GraphQL
│       ├── api.py            # URL и Client-ID GraphQL API
│       ├── data.py           # датаклассы и парсеры ответов
│       ├── followers.py      # загрузка фолловеров стримера
│       ├── following.py      # загрузка подписок пользователя
│       └── userdata.py       # загрузка данных пользователя
├── EyeAnalytics/             # аналитика данных сервиса Eye
└── Eye/                      # Go-сервис сбора стримов/зрителей (PostgreSQL + Redis)
    ├── database/             # подключение и сохранение в PostgreSQL/Redis
    ├── loader/               # HTTP-клиент GraphQL с ретраями
    ├── streams/              # загрузка активных стримов
    ├── users/                # загрузка данных пользователя
    └── viewers/              # загрузка зрителей/чатеров стрима
```

Подробные README находятся в каждой подпапке проекта.

## Общие сведения о GraphQL API

Все компоненты используют один и тот же внутренний endpoint Twitch GraphQL:

- URL: `https://gql.twitch.tv/gql`
- `Client-ID`: `kd1unb4b3q4t58fwlpcbzcbnm76a8fp`
- Метод: `POST`, тело — JSON с полями `query` и `variables`
- Заголовок `Content-Type: text/plain;charset=UTF-8` (в Go-сервисе `Eye`) или обычный JSON-запрос через `requests` в Python

API не является официальным публичным API Twitch, поэтому запросы могут ограничиваться (rate limit, блокировка chatters API) и менять формат ответа. В сервисе `Eye` предусмотрены повторные попытки и обработка ошибок GraphQL (`errors`).

## Python-утилиты (`Vtubers/util/`)

Каталог `Vtubers/util/` содержит модули для работы с Twitch GraphQL. Запускать скрипты нужно из каталога `Vtubers/util/` (или добавив его в `sys.path`), поскольку импорты внутри модулей абсолютные (`from data import ...`, `from api import ...`). Ноутбук `Vtubers/vtube_analytics.ipynb` импортирует их как пакет `util.*`, поэтому запускаться он должен из каталога `Vtubers/`.

### `api.py`

Константы подключения:

```python
API_URL = "https://gql.twitch.tv/gql"
API_CLIENT_ID = "kd1unb4b3q4t58fwlpcbzcbnm76a8fp"
```

### `data.py`

Модели данных и функции разбора ответов:

- `UserData` — `id`, `login`, `created_at`, `deleted_at`, `follows_count`;
- `FollowerData` — `user: Optional[UserData]`, `followed_at: datetime`;
- `json_to_user_data(data)` — преобразование JSON-узла пользователя в `UserData`;
- `json_to_follower_data(data)` — преобразование ребра списка фолловеров/подписок в `FollowerData`.

### `followers.py`

Загружает всех фолловеров стримера постранично (курсор `after`, по 100 записей на страницу).

```bash
cd Vtubers/util
python3 followers.py <streamer>
```

Программный вызов:

```python
from followers import get_followers

followers = get_followers("xkamysh", log=True)  # параметры: log, repeat_times, repeat_delay
```

Параметры `get_followers(streamer, log=False, repeat_times=5, repeat_delay=1.0)`:

- возвращает `List[FollowerData]` или `None` при ошибке загрузки;
- повторяет запрос до `repeat_times` раз с задержкой `repeat_delay` секунд;
- продолжает загрузку, пока `pageInfo.hasNextPage` истинно.

### `following.py`

Загружает список подписок пользователя (на кого подписан пользователь) аналогично `followers.py`.

```bash
cd Vtubers/util
python3 following.py <user>
```

Программный вызов: `get_following(user, log=False, repeat_times=5, repeat_delay=1.0)`.

### `userdata.py`

Загружает краткие данные пользователя по `login` или `id`:

- `get_userdata(id: int, log: bool = False) -> Optional[UserData]`;
- `get_userdata_by_login(login: str, log: bool = False) -> Optional[UserData]`.

```bash
cd Vtubers/util
python3 userdata.py <login>
```

Возвращает `None`, если пользователь не найден.

## Ноутбуки аналитики

### `Twitch/`

- `followers_analytics.ipynb` — пример построения гистограммы дат подписок стримера (использует `followers.py` из `Vtubers/util/`; для импорта нужно добавить путь к `Vtubers/util` в `sys.path`);
- `userdata.ipynb` — исследование пользователей Twitch: бинарный поиск диапазона существующих ID аккаунтов, анализ подписок.

### `Vtubers/`

Основной ноутбук `vtube_analytics.ipynb` содержит анализ русскоязычных витуберов:

- загрузка списка витуберов из `data/vtubers.txt` (формат: `id # login`, строки с `#` без ID игнорируются);
- загрузка фолловеров с кэшированием в CSV (`data/.temp/followers_<год>_<месяц>_<день>.csv`);
- графики роста аудитории, уникальных фолловеров, живой аудитории;
- метрики уникальности витуберов (доля фолловеров, подписанных только на одного/несколько витуберов);
- кластеризация витуберов по векторам фолловеров (`DBSCAN`, `HDBSCAN`, `TSNE`);
- загрузка метаданных сообщений/видео в `data/.temp/message`, `data/.temp/video`, `data/.temp/videos`;
- сохранение интерактивных графиков в `Vtubers/Graphics/`.

Ноутбук импортирует `util` как локальный пакет (`from util.followers import ...`), поэтому запускать его нужно из каталога `Vtubers/`.

### `EyeAnalytics/`

`main.ipynb` подключается к PostgreSQL с данными сервиса `Eye`, выгружает таблицы `parse_data`, `stream_parse`, `viewer_parse`, строит векторы стримеров по зрителям и кластеризует стримеров (`TSNE`, `HDBSCAN`/`DBSCAN`). SQL-примеры запросов приведены в первых ячейках ноутбука. Файлы `dumpfile-*` — дампы/выгрузки (игнорируются `.gitignore`).

## Сервис `Eye` (Go)

Расположен в `Eye/`. Многопоточный сборщик данных о стримах и их зрителях с сохранением в PostgreSQL и кэшированием пользователей в Redis.

### Архитектура

- `main.go` — точка входа, пулы горутин:
  - `StreamsParseThreadPoolSize = 8` — обработка стримов и загрузка зрителей;
  - `UsersParseThreadPoolSize = 16` — загрузка/кэширование данных пользователей;
  - цикл каждые 10 минут: `streams.ForceLoad()` → сохранение `parse_data` и `stream_parse` → постановка стримов в очередь → для каждого чатера сохранение `viewer_parse`.
- `loader/loader.go` — HTTP-запрос к GraphQL с ретраями (`MaxRetries = 5`, `RetryWait = 3s`);
- `streams/loader.go` — загрузка активных стримов (RU, тег `Vtuber`, `RECENT`, по 30 на страницу) с ID, зрителями, превью, broadcaster ID/login, заголовком;
- `viewers/loader.go` — загрузка чатеров канала (`moderators`, `viewers`, `vips`) с повторами при блокировке API (`RepeatAmount = 15`, `Timeout = 2s`) и объединением результатов до прекращения прироста;
- `users/loader.go` — загрузка данных пользователя по `login` (ID, login, аватар, даты, описание, язык);
- `database/saver.go` — подключение к PostgreSQL (`pgx/v5`) и Redis (`go-redis/v9`), создание таблиц и операции записи/кэширования;
- `data.go`, `database_data.go` — структуры данных GraphQL и БД.

### Переменные окружения

| Переменная | Назначение |
| --- | --- |
| `EYE_OF_VOIDLEKO_DATABASE_USER` | пользователь PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_PASSWORD` | пароль PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_HOST` | хост PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_PORT` | порт PostgreSQL |
| `EYE_OF_VOIDLEKO_DATABASE_DNAME` | имя базы данных |
| `EYE_OF_VOIDLEKO_REDIS_HOST` | хост Redis |
| `EYE_OF_VOIDLEKO_REDIS_PORT` | порт Redis |
| `EYE_OF_VOIDLEKO_REDIS_PASSWORD` | пароль Redis |

### Схема PostgreSQL

Таблицы создаются константой `CreateQuery` в `database/saver.go`:

- `parse_data` — один запуск парсинга (`parse_id`, `time`);
- `stream_parse` — стрим на момент парсинга (`stream_parse_id`, `parse_id`, `stream_id`, `title`, `preview_image_url`, `viewers_count`, `broadcaster_id`, `broadcaster_login`);
- `viewer_parse` — зритель/чатер стрима (`viewer_parse_id`, `stream_parse_id`, `user_id`, `login`, `profile_image_url`, `created_at`, `updated_at`, `deleted_at`, `description`, `language`).

Связи: `stream_parse.parse_id → parse_data.parse_id`, `viewer_parse.stream_parse_id → stream_parse.stream_parse_id`.

Redis используется как кэш данных пользователей по ключу `login` с TTL 24 часа (`ReadUserData` / `CacheUserData`).

### Запуск

Через Docker Compose (поднимает PostgreSQL 17, Redis и приложение):

```bash
cd Eye
docker compose up --build -d
```

Локальная сборка:

```bash
cd Eye
go mod download
go build -o app .
# задать переменные окружения и запустить ./app
```

## Данные и кэши

- `Vtubers/data/vtubers.txt` — основной список витуберов: `twitch_id # login` (строки-комментарии игнорируются);
- `Vtubers/data/vtubers_old.txt`, `vtubers_old2.txt` — предыдущие версии списков (в old — логины, в old2 — `id # login`);
- `Vtubers/data/.temp/` — большой локальный кэш (CSV фолловеров, JSON сообщений/видео); как правило, не коммитится полностью и занимает десятки гигабайт;
- `Vtubers/Graphics/` — сохранённые HTML-графики;
- `EyeAnalytics/dumpfile-*` — дампы данных (игнорируются git).

## Требования и окружение

- Python 3.10+ (используются `dataclasses`, `typing`, `Optional`, f-строки; в виртуальном окружении проекта — Python 3.14);
- Python-пакеты для ноутбуков: `requests`, `numpy`, `pandas`, `matplotlib`, `plotly`, `scikit-learn`, `psycopg2`, `ipykernel`;
- Go 1.25.5 (см. `Eye/go.mod`);
- PostgreSQL 17 и Redis для сервиса `Eye` (или Docker Compose);
- Docker и Docker Compose — опционально для запуска `Eye`.

## Известные особенности

- Сервис использует неофициальный GraphQL API Twitch с захардкоженным публичным `Client-ID`; возможны ограничения и блокировки.
- В `Eye/main.go` для сохранения пользователей используется `database.UserData`, а `CacheUserData` в текущем коде не вызывается — кэш Redis читается в `ReadUserData`; при отсутствии записи данные загружаются заново.
- В `Eye/users/loader.go` объявлен `package streams` (при импорте в `main.go` используется алиас `users`); это не мешает сборке, но имя пакета отличается от имени каталога.
- В `Eye/database_data.go` и `Eye/data.go` есть дублирующиеся структуры; фактически используются структуры из соответствующих подпакетов и `data.go`.
- В `Vtubers/util/following.py` запрос формирует поле `follows`, но разбор ответа обращается к `data['data']['user']['followers']`; при использовании стоит проверить/исправить ключ на `follows`.
- В ноутбуках `Twitch/*.ipynb` импорт утилит ещё использует путь `../util/`, тогда как каталог `util` перенесён в `Vtubers/util/` — при запуске нужно скорректировать `sys.path` или обновить импорты.
- Ноутбуки содержат исследовательский код с закомментированными путями и ручными настройками (имена стримеров, даты, пороги кластеризации); перед запуском их нужно адаптировать под свои данные.
- Большие каталоги данных (`.venv/`, `Vtubers/data/.temp/`) не являются частью исходного кода и не должны документироваться/коммититься.

## Дополнительная документация

- [README.md](./README.md) — краткое описание на английском;
- [RU_README.md](./RU_README.md) — краткое описание на русском;
- README в подпапках: `Eye/README.md`, `EyeAnalytics/README.md`, `Twitch/README.md`, `Vtubers/README.md`, `Vtubers/data/README.md`, `Vtubers/Graphics/README.md`, `Vtubers/util/README.md`.
