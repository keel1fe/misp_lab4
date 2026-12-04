MISPISIT — исходники интерфейса версии 0.0.4

1. Скопируйте app.py, папку templates, папку static и Dockerfile в корень проекта.
2. Не заменяйте database.py, models.py и requirements.txt: они уже подходят к текущему коду.
3. Скачайте Bootstrap 5.3.3 в static/vendor из PowerShell, находясь в корне проекта:

New-Item -ItemType Directory -Force .\static\vendor | Out-Null
Invoke-WebRequest "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" -OutFile ".\static\vendor\bootstrap.min.css"
Invoke-WebRequest "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" -OutFile ".\static\vendor\bootstrap.bundle.min.js"

4. Проверка файлов:
Get-ChildItem .\static\vendor

Должны присутствовать bootstrap.min.css и bootstrap.bundle.min.js.
Bootstrap загружается локально из образа; при открытии сайта внешний CDN не нужен.

ВАЖНО:
- В текущем интерфейсе ссылка на видео сохраняется как URL. Реальной загрузки видеофайла нет.
- Показатели перемоток, эмоций и вовлечённости не выдумываются: текущая модель БД их не хранит.
- Перед публикацией образа проверьте локальную работу приложения и Compose.
- Финальный docker-compose.yml использует опубликованный GitVerse-образ 0.0.4 и не содержит build.
