# Автономная установка на Windows x64

Папка содержит закреплённые официальные дистрибутивы и Python wheels. Интернет
для установки не нужен. Платформа 1С и её лицензия сюда не входят.

Архивы больше 100 МБ сохранены частями `.part-00`, `.part-01`, чтобы обычный Git
и GitHub могли хранить проект без Git LFS. Установщик собирает их потоково и
проверяет SHA-256 до распаковки.

1. Скопируйте весь репозиторий на рабочую машину.
2. Откройте PowerShell в корне проекта.
3. Выполните:

```powershell
powershell -ExecutionPolicy Bypass -File .\offline\install-windows.ps1 -InstallKilo
```

Ключ `-InstallKilo` необязателен. Без него runtime распаковываются, а VSIX можно
установить вручную через **Extensions: Install from VSIX**.

После установки скопируйте `.v8-project.json.example` в `.v8-project.json`,
укажите пути и запустите:

```powershell
.\offline\runtime\python\python.exe .\tools\ai1c.py doctor
.\offline\runtime\python\python.exe .\tools\ai1c.py verify-vendor
.\offline\runtime\python\python.exe .\tools\ai1c.py offline-audit
```

Для запуска vendored `web-test` используйте `tools\web-test.ps1`: он задаёт
локальный `PLAYWRIGHT_BROWSERS_PATH`, поэтому Playwright не пытается скачать
Chromium.

Контрольные суммы закреплены в `dependency-lock.json`; официальные списки Node
и Kilo находятся в `checksums/`.
