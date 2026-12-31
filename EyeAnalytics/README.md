# EyeAnalytics

Папка для анализа данных, собранных сервисом `Eye` (PostgreSQL).

> **Заметка автора:** в этой папке сохраняются дампы базы данных в разные моменты времени работы скрипта `Eye` на внешнем сервере. После дампа базы данных она полностью чистилась.

## Что делает ноутбук

Ноутбук `main.ipynb`:

1. Подключается к PostgreSQL через `psycopg2` с данными сервиса `Eye`.
2. Выгружает таблицы `parse_data`, `stream_parse`, `viewer_parse`.
3. Строит для каждого стримера вектор посещаемости по уникальным `user_id` зрителей.
4. Понижает размерность (`sklearn.manifold.TSNE`, косинусная метрика) и кластеризует стримеров (`sklearn.cluster.HDBSCAN`).
5. Строит интерактивный scatter-график через `plotly.express`.

В первых ячейках приведены примеры SQL-запросов: посещения пользователя по стримерам, зрители стримера, список стримеров.

## Файлы

- `main.ipynb` — ноутбук анализа;
- `dumpfile-*` — дампы/выгрузки базы данных в разные моменты работы `Eye` (очень большие, несколько гигабайт каждый; игнорируются `EyeAnalytics/.gitignore` по шаблону `dumpfile-*`).

После снятия дампа база данных полностью очищалась, поэтому каждый дамп соответствует отдельному отрезку работы сервиса `Eye` на внешнем сервере.

## Структура таблиц

Во всех базах данных (во всех трёх инстансах PostgreSQL и в дампах) используется одинаковая схема из трёх таблиц, создаваемых сервисом `Eye`. Таблицы связаны внешними ключами: `stream_parse.parse_id → parse_data.parse_id`, `viewer_parse.stream_parse_id → stream_parse.stream_parse_id`.

```sql
CREATE TABLE parse_data (
	parse_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	time     TIMESTAMPTZ NOT NULL
);
CREATE TABLE stream_parse (
	stream_parse_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	parse_id          INTEGER NOT NULL,
	stream_id         BIGINT NOT NULL,
	title             TEXT NOT NULL,
	preview_image_url TEXT,
	viewers_count     INTEGER NOT NULL,
	broadcaster_id    BIGINT NOT NULL,
	broadcaster_login TEXT NOT NULL,

	CONSTRAINT fk_stream_parse_parse_data
		FOREIGN KEY (parse_id)
		REFERENCES parse_data (parse_id)
);
CREATE TABLE viewer_parse (
	viewer_parse_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	stream_parse_id   INTEGER NOT NULL,
	user_id           BIGINT NOT NULL,
	login             TEXT NOT NULL,
	profile_image_url TEXT,
	created_at        TIMESTAMPTZ NOT NULL,
	updated_at        TIMESTAMPTZ,
	deleted_at        TIMESTAMPTZ,
	description       TEXT NOT NULL,
	language          TEXT NOT NULL,

	CONSTRAINT fk_viewer_parse_stream_parse
		FOREIGN KEY (stream_parse_id)
		REFERENCES stream_parse (stream_parse_id)
);
```

### `parse_data` — запуски парсинга

Одна строка соответствует одному циклу парсинга (выполняется каждые 10 минут).

| Поле       | Тип           | Ограничения             | Описание               |
| ---------- | ------------- | ----------------------- | ---------------------- |
| `parse_id` | `INTEGER`     | `PRIMARY KEY`, identity | Идентификатор запуска  |
| `time`     | `TIMESTAMPTZ` | `NOT NULL`              | Время запуска парсинга |

### `stream_parse` — стримы на момент парсинга

Одна строка соответствует одному активному стриму (язык `RU`, тег `Vtuber`), обнаруженному в конкретном запуске парсинга.

| Поле                | Тип       | Ограничения                   | Описание                                     |
| ------------------- | --------- | ----------------------------- | -------------------------------------------- |
| `stream_parse_id`   | `INTEGER` | `PRIMARY KEY`, identity       | Идентификатор записи о стриме                |
| `parse_id`          | `INTEGER` | `NOT NULL`, FK → `parse_data` | Запуск парсинга, к которому относится запись |
| `stream_id`         | `BIGINT`  | `NOT NULL`                    | Идентификатор стрима Twitch                  |
| `title`             | `TEXT`    | `NOT NULL`                    | Название стрима                              |
| `preview_image_url` | `TEXT`    | допускает `NULL`              | URL превью стрима                            |
| `viewers_count`     | `INTEGER` | `NOT NULL`                    | Количество зрителей стрима                   |
| `broadcaster_id`    | `BIGINT`  | `NOT NULL`                    | Идентификатор стримера (канала)              |
| `broadcaster_login` | `TEXT`    | `NOT NULL`                    | Логин стримера (канала)                      |

### `viewer_parse` — зрители/чатеры стрима

Одна строка соответствует одному пользователю, находившемуся среди зрителей/чатеров стрима на момент парсинга.

| Поле                | Тип           | Ограничения                     | Описание                                   |
| ------------------- | ------------- | ------------------------------- | ------------------------------------------ |
| `viewer_parse_id`   | `INTEGER`     | `PRIMARY KEY`, identity         | Идентификатор записи о зрителе             |
| `stream_parse_id`   | `INTEGER`     | `NOT NULL`, FK → `stream_parse` | Стрим, на котором был замечен пользователь |
| `user_id`           | `BIGINT`      | `NOT NULL`                      | Идентификатор пользователя Twitch          |
| `login`             | `TEXT`        | `NOT NULL`                      | Логин пользователя                         |
| `profile_image_url` | `TEXT`        | допускает `NULL`                | URL аватара пользователя                   |
| `created_at`        | `TIMESTAMPTZ` | `NOT NULL`                      | Дата создания аккаунта пользователя        |
| `updated_at`        | `TIMESTAMPTZ` | допускает `NULL`                | Дата последнего обновления аккаунта        |
| `deleted_at`        | `TIMESTAMPTZ` | допускает `NULL`                | Дата удаления аккаунта (если удалён)       |
| `description`       | `TEXT`        | `NOT NULL`                      | Описание профиля пользователя              |
| `language`          | `TEXT`        | `NOT NULL`                      | Язык аккаунта пользователя                 |

## Базы данных для восстановления дампов

`docker-compose.yml` поднимает три независимых инстанса PostgreSQL 17 (по образцу БД из `Eye`) с одинаковыми учётными данными `admin`/`admin` и БД `eyeofvoidleko`:

| Сервис                     | Порт на хосте |
| -------------------------- | ------------- |
| `eye-analytics-database-1` | `5433`        |
| `eye-analytics-database-2` | `5434`        |
| `eye-analytics-database-3` | `5435`        |

Порты проброшены на `0.0.0.0`, поэтому базы доступны извне по IP устройства (при необходимости откройте порты в файрволе).

Запуск (из каталога `EyeAnalytics`):

```bash
docker compose up -d
```

Восстановление дампа выполняется локальным `psql` через порт нужного инстанса, например во второй (порт `5434`):

```bash
psql -h localhost -p 5433 -U admin -d eyeofvoidleko < dumps/dumpfile-2026-09-24-12-41-00
psql -h localhost -p 5434 -U admin -d eyeofvoidleko < dumps/dumpfile-2026-11-06-14-11-00
psql -h localhost -p 5435 -U admin -d eyeofvoidleko < dumps/dumpfile-2026-12-14-11-57-18
```

У каждого инстанса свой volume (`postgres_data_1/2/3`), поэтому данные не пересекаются. Порт `5432` не используется, чтобы не конфликтовать с БД из `Eye`.
