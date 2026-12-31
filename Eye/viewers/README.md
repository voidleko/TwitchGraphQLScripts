# Eye/viewers

Пакет `viewers` загружает список зрителей/чатеров канала Twitch.

## Содержимое

`loader.go`:

- `ViewersPageQuery` — GraphQL-запрос `user(login, lookupType: ALL) { channel { chatters { count, moderators { login }, viewers { login }, vips { login } } } }`;
- `RepeatAmount = 15`, `Timeout = 2s` — параметры повторов при блокировке chatters API;
- `loadPage(login)` — загружает страницу чатеров; если API вернул `count == 0` (признак блокировки) или произошла сетевая ошибка, ждёт `Timeout` и повторяет до `RepeatAmount` раз; при неудаче возвращает пустую структуру;
- `ForceLoad(login string) []string` — многократно вызывает `loadPage` и накапливает уникальные логины модераторов, зрителей и VIP до тех пор, пока список не перестанет расти.

## Использование

Возвращает слайс логинов чатеров (`[]string`). Используется в `Eye/main.go` в воркерах стримов; каждый логин затем ставится в очередь воркеров пользователей.
