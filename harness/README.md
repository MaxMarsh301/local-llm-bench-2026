# harness/ — скрипты и материалы прогонов

Аутентичные артефакты стенда, которыми выполнялись 20 замеров. Пути внутри — пути исходной машины; что заменять — в [../reproduce.md](../reproduce.md#замена-путей). Секреты (ключи, env прокси) в каталог намеренно не входят.

## Файлы

| Файл | Назначение |
|---|---|
| `new_instance.py` | подготовка чистого `DSH_HOME`/workspace под один тест: overlay из шаблона с нужной моделью, копия референсов; для `deepseek-flash` — подстановка провайдера `deepseek-official` и приватный `.credentials.yaml` |
| `start_dsh.sh` / `stop_dsh.sh` | старт/остановка systemd-юнита `dsh-bench-test@<slug>`; старт записывает WebUI URL с токеном в `homes/<slug>/host-access.txt` |
| `drive.py` | управление сессией: `create` (preset `standard`), `prompt` (отправка `prompt.md`), `wait` (ожидание конца хода), `state` |
| `collect.py` | сбор метрик прогона: session-лог DSH + лог ingress + телеметрия → `metrics.json`, `session-summary.json`, `final-answer.md` |
| `snapshot.py` | снимок памяти/GPU и последних операций загрузки (`memory-after.json`) |
| `telemetry_logger.py` | периодическая телеметрия (5 с): CPU/DIMM/GPU/RAM в `results/<slug>/telemetry.jsonl` |
| `local_auth_proxy.py` | локальный auth-прокси `127.0.0.1:41000` → авторизованный апстрим (для Chrome for Testing) |
| `overlay.template.yml` | overlay тестового DSH: провайдер `anton-local-bench`, каталог из 19 локальных моделей, compaction/trusted-hosts |
| `prompt.md` | тестовый промпт (one-shot: интерактивный 3D-магазин на Three.js) |
| `models.json` | каталог из 20 прогонов: id, движок, квант, размер, контекст, слои, ускорение, vision |
| `references/` | референсы теста: план, GLB-модель, превью, текстовый fallback |
| `service/dsh-bench-test.sh` | раннер тестового DSH из юнита: прокси-окружение, auth-прокси, телеметрия, запуск `dsh --profile web --patch ...` |
| `service/dsh-bench-test@.service` | systemd user-юнит раннера |
| `engines/ninfer-qwen4-serve.sh` | обёртка NInfer-all: `--vision --default-reasoning-effort max --api-key` |
| `engines/llama-b13604-muse-serve.sh` | обёртка llama.cpp b13604 (CUDA 12.8): `--reasoning-effort xhigh` |
| `engines/basalt/*.json` | конфиги движка Basalt: Qwen4 NVFP4, Mistral 5 Nano, Inkling 2 Mini |
| `chrome/google-chrome` | обёртка Google Chrome → Chrome for Testing с локальным прокси (для headless-проверок агента) |

## Зависимости раннера

- `zstd` (разбор session-логов), Python 3 с `PyYAML` (только `new_instance.py` с DeepSeek);
- systemd user-сессия с шиной D-Bus (юниты стартуют через `busctl`);
- приватные файлы: ключ DeepSeek (для прогона 20), env-файл прокси, ключ ingress — их нет в репозитории.
