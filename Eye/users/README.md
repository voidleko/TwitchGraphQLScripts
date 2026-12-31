# Eye/users

Пакет для загрузки данных пользователя Twitch по логину.

> Примечание: в файле `loader.go` объявлен `package streams` (не `users`). В `Eye/main.go` пакет импортируется с алиасом `users`, поэтому сборка работает, но имя пакета не совпадает с каталогом.

## Содержимое

`loader.go`:

- `UserQuery` — GraphQL-запрос `user(id, login, lookupType: ALL)` с полями `id`, `login`, `profileImageURL`, `createdAt`, `updatedAt`, `deletedAt`, `description`, `settings { preferredLanguageTag }`;
- `ForceLoad(login string) UserData` — загружает данные пользователя через `loader.LoadWithRetries`. При ошибке сети возвращает заглушку (`ID = 0`, `Language = "UNDEF"`, `CreatedAt = now`). При ошибке разбора или ошибках GraphQL — паникует.

## Выходные данные

`UserData`: `ID`, `Login`, `ProfileImageURL`, `CreatedAt`, `UpdatedAt`, `DeletedAt`, `Description`, `Language`.

Используется в `Eye/main.go` для записи `viewer_parse` (с проверкой кэша Redis в `database.Saver`).
