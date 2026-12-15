# Observability Stack: Prometheus + Grafana + Alertmanager + Loki

Локальный стенд наблюдаемости (Observability-as-Code) на базе Docker Compose. Демонстрирует сбор метрик по **Golden Signals**, централизованный сбор JSON-логов, алертинг и автоматический **Provisioning** дашбордов и источников данных в Grafana.

![Grafana Golden Signals & Loki Logs](./docs/dashboard.png)

![Grafana Golden Signals & Loki Logs](./docs/alert.png)

## Архитектура

~~~text
                 ┌── /metrics ──► Prometheus ──► Alertmanager (:9093)
demo-app (:8080) ┤                     │
                 └── JSON logs ─► Promtail ──► Loki (:3100)
                                       │            │
                                       ▼            ▼
                                   Grafana (:3000) [Provisioned]
~~~

## Компоненты

- **demo-app (Python):** HTTP-сервис с эндпоинтами `/`, `/slow` (600ms), `/error` (HTTP 500), `/metrics` (`prometheus_client`) и структурированным JSON-логированием.
- **Prometheus & Alertmanager:** сбор метрик, правила алертинга (`DemoAppDown`, `HighErrorRate > 5%`, `HighLatencyP95 > 400ms`).
- **Loki & Promtail:** агрегация логов приложения с парсингом JSON через LogQL (`{job="demo-app"} | json`).
- **Grafana:** автоматический провижининг датасорсов (`Prometheus`, `Loki`) и готового дашборда **Service Golden Signals & Logs**.

## Запуск и тестирование

1. Поднимите стек:
   ~~~bash
   docker compose up -d --build
   ~~~
2. Откройте интерфейсы:
   - **Grafana:** `http://localhost:3000` (логин/пароль: `admin` / `admin`) → *Dashboards → Observability → Service Golden Signals & Logs*
   - **Prometheus:** `http://localhost:9090` (вкладка *Alerts*)
   - **Alertmanager:** `http://localhost:9093`

3. Сгенерируйте нагрузку и ошибки (PowerShell), чтобы увидеть графики, логи и срабатывание алертов `HighErrorRate` / `HighLatencyP95`:
   ~~~powershell
   1..30 | ForEach-Object {
     Invoke-WebRequest http://localhost:8080/ -UseBasicParsing | Out-Null
     if ($_ % 5 -eq 0) { try { Invoke-WebRequest http://localhost:8080/error -UseBasicParsing | Out-Null } catch {} }
     if ($_ % 7 -eq 0) { Invoke-WebRequest http://localhost:8080/slow -UseBasicParsing | Out-Null }
   }
   ~~~

4. Остановка:
   ~~~bash
   docker compose down -v
   ~~~
