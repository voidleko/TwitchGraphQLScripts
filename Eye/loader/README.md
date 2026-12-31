# Eye/loader

Пакет `loader` — низкоуровневый HTTP-клиент для Twitch GraphQL API с повторными попытками.

## Содержимое

`loader.go`:

- константы `ApiUrl = "https://gql.twitch.tv/gql"`, `ApiClientID`, `MaxRetries = 5`, `RetryWait = 3s`;
- `LoadOnce(body io.Reader) ([]byte, error)` — один POST-запрос к GraphQL API: устанавливает заголовки `Content-Type` и `Client-ID`, проверяет статус 200, разбирает ответ и ошибки GraphQL (`errors`);
- `LoadWithRetries(body io.Reader) ([]byte, error)` — до 5 попыток с задержкой `RetryWait` между ними.

## Использование

Пакет используется подпакетами `streams`, `users`, `viewers` сервиса `Eye`. Тело запроса (`io.Reader`) — JSON с `query` и `variables`. При ошибке/не 200/наличии `errors` возвращается ошибка.
