# AI чат с MCP для Markdown

Небольшое приложение: браузерный чат общается с DeepSeek по WebSocket, а модель может вызывать инструменты MCP для чтения и создания локальных `.md` файлов.

## Требования

- Python **3.15** (строго)
- `fastapi[standard]`
- Переменная `ANYMODEL_API_KEY` (или `LLM_API_KEY`) с ключом AnyModel

По умолчанию используется `https://anymodel.org/v1/chat/completions` и модель `ds/deepseek-v4.1-flash-uncensored`. Адрес и модель можно поменять через `LLM_API_URL` и `LLM_MODEL`. Запросы отправляются с `stream: false`, чтобы сервер получил полный JSON-ответ и мог обработать `tool_calls`.

## Запуск (PowerShell)

```powershell
Set-Location 'C:\Users\yegor\Documents\Codex\2026-12-10\ai-mcp-python-js-mcp-md'
py -3.15 -m venv .venv
\.venv\Scripts\python.exe -m pip install "fastapi[standard]"
```

Активация окружения не нужна. Запустите каждый сервер в отдельном окне PowerShell.

```powershell
Set-Location 'C:\Users\yegor\Documents\Codex\2026-12-10\ai-mcp-python-js-mcp-md'
\.venv\Scripts\python.exe -m uvicorn mcp_server:app --host 0.0.0.0 --port 8001
```

Во втором окне задайте переменные и запустите чат:

```powershell
Set-Location 'C:\Users\yegor\Documents\Codex\2026-12-10\ai-mcp-python-js-mcp-md'
$env:ANYMODEL_API_KEY = "ваш-ключ-AnyModel"
$env:MCP_URL = "http://127.0.0.1:8001/mcp"
$env:SSL_CERT_FILE = (& .\.venv\Scripts\python.exe -c "import certifi; print(certifi.where())").Trim()
\.venv\Scripts\python.exe -m uvicorn chat_server:app --host 0.0.0.0 --port 8000
```

`SSL_CERT_FILE` использует CA bundle, который устанавливается вместе с `fastapi[standard]`; если `certifi` не найден, повторите установку зависимостей этой командой.

## Если AnyModel отвечает `model_not_found`

Получите доступные модели через каталог AnyModel и укажите точный `id` из ответа:

```powershell
$key = if ($env:ANYMODEL_API_KEY) { $env:ANYMODEL_API_KEY } else { $env:LLM_API_KEY }
$models = Invoke-RestMethod 'https://anymodel.org/v1/models' -Headers @{ Authorization = "Bearer $key" }
$models.data | Where-Object id -Match 'deepseek' | Select-Object id
$env:LLM_MODEL = 'вставьте-точный-id-из-каталога'
```

После смены `LLM_MODEL` перезапустите чат-сервер.

Откройте `http://localhost:8000`. Файлы располагаются в папке `markdown/` рядом с `mcp_server.py`; путь можно сменить переменной `MARKDOWN_DIR`. MCP доступен в локальной сети по адресу `http://<адрес-компьютера>:8001/mcp`.

MCP использует JSON-RPC 2.0 с методами `initialize`, `tools/list` и `tools/call`. Системная инструкция просит ассистента запросить подтверждение перед созданием файла; сервер сам не ведёт отдельный механизм подтверждений.

## Файлы проекта

- `chat_server.py` — FastAPI, WebSocket, вызов DeepSeek и прокси вызовов MCP.
- `mcp_server.py` — MCP JSON-RPC HTTP сервер с инструментами `list_markdown`, `read_markdown`, `create_markdown`.
- `index.html` — одностраничный интерфейс без библиотек.

## Демонстрация

Видео и GIF демонстрации в эту версию пока не добавлены.

