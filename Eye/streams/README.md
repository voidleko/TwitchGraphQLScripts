# Eye/streams

Пакет `streams` загружает активные стримы через Twitch GraphQL.

## Содержимое

`loader.go`:

- структуры запроса/ответа GraphQL (`VtubersPageQuery`, `VtubersPageRequest`, `VtubersPageResponse`, `StreamData`);
- `VtubersPageQuery` — запрос `streams(first, options, after)` с полями `id`, `viewersCount`, `previewImageURL`, `broadcaster { id, login, broadcastSettings { title } }`;
- `ForceLoad() []StreamData` — постраничная загрузка всех страниц (`first = 30`, `options`: язык `RU`, тег `Vtuber`, сортировка `RECENT`), с использованием `loader.LoadWithRetries`. При ошибке загрузки страницы возвращает уже собранные данные; при ошибке разбора JSON/GraphQL — паникует (`log.Panicf`).

## Выходные данные

`StreamData`: `ID`, `ViewersCount`, `PreviewImageURL`, `BroadcasterID`, `BroadcasterLogin`, `Title`.

Используется в `Eye/main.go` в бесконечном цикле сбора.
