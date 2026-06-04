# Плейсхолдеры

## Инфраструктурные — подставляет `init_project.py` при развёртывании

| Плейсхолдер | Что | Пример |
|---|---|---|
| `{{BRAND}}` | название проекта/бренда | Acme |
| `{{PROD_DOMAIN}}` | прод-домен (канонический) | example.com |
| `{{STAGING_DOMAIN}}` | staging-домен | staging.example.com |
| `{{PROD_CONTAINER}}` | имя docker-контейнера прода | example-landing |
| `{{STAGING_CONTAINER}}` | имя docker-контейнера staging | new-example-landing |
| `{{PROD_DIR}}` | каталог прод-проекта на сервере | /root/example-landing |
| `{{STAGING_DIR}}` | каталог staging на сервере | /root/new-example-landing |

Webroot = `<DIR>/html`, nginx-конфиг = `<DIR>/nginx.conf` (так устроены compose-проекты на сервере).

## Контентные — НЕ трогаются init'ом

Плейсхолдеры скелета лендинга (`{{TITLE}}`, `{{HERO_*}}`, `{{OG_*}}`, `{{CTA_*}}` …) и аналитики
(`{{METRIKA_ID}}`, `{{GA4_ID}}`, `{{YANDEX_VERIFICATION}}`, `{{GOOGLE_VERIFICATION}}`) — часть
шаблона `new-landing`. Они остаются как есть и заполняются позже при генерации лендинга/подключении
аналитики. `init_project.py` заменяет **только** инфраструктурный список выше (whitelist).
