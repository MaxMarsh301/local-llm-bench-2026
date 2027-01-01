# Как повторить запуски

Пошаговая инструкция по повтору каждого из 20 прогонов. Параметры всех прогонов — в [parameters.md](parameters.md); таблицы результатов — в [results/](results/). Скрипты и материалы — в [harness/](harness/README.md).

Пайплайн одного прогона: **движок модели → ingress моделей → чистый DSH-инстанс → сессия с промптом → сбор метрик → остановка**. Прогоны выполнялись строго по одному, без параллели.

## 0. Что понадобится

- Железо и ОС как на стенде (см. [parameters.md](parameters.md#стенд)); NVIDIA-драйвер с поддержкой sm_120 (проверялся на 615.71.09).
- Node.js 24+, Python 3 (нужны `PyYAML` для `new_instance.py` с DeepSeek и `zstd`-бинарь для `collect.py`).
- npm-пакет `@deepseek-ai/dsh@0.3.0-rc.4` (установка в каталог рантаймов, см. шаг 5).
- Движки: NInfer-all 2026-12-17.4 (cuda13.4), Basalt v0.10.0, Basalt v0.5.7+PR (ветка `inkling2-5080-setup`), llama.cpp b13604 (cuda 12.8 runtime), llama.cpp b12588-mix (форк unsloth).
- Файлы весов из [таблицы источников](parameters.md#модели-и-файлы-весов) (Hugging Face, лицензации там же).
- Ingress моделей `anton-llm` — закрытый проект автора стенда. Он не входит в репозиторий; требования к аналогу — в шаге 3.
- Для DeepSeek Flash (low): API-ключ DeepSeek (в репозитории отсутствует).
- Внешний HTTP-прокси с авторизацией (для выхода тестового DSH во внешнюю сеть: CDN Three.js, headless Chrome). Значения не публикуются.

## 1. Файлы моделей

Разложите файлы по каталогам исходного стенда (пути внутри команд ниже):

- `/srv/llm/models/qwen4-35b-a3b-q8_0/` — `.ninfer` Q8_0 + n-gram таблицы BF16 и Q8_0;
- `/srv/llm/models/qwen4-35b-a3b-ud-q4_k_m/`, `.../qwen4-35b-a3b-iq4_xs/` — `.ninfer` UD-Q4_K_M и UD-IQ4_XS + n-gram таблица IQ4_NL;
- `/srv/llm/models/qwen38-flash-next-q2_0/` — `.ninfer` Flash-Next Q2_0 + n-gram IQ4_NL;
- `/srv/llm/models/basalt/` — паки `.basalt` (Qwen4 NVFP4, Mistral 5 Nano, Inkling NVFP4-MX8);
- `/srv/llm/models/basalt-v0.10.0-linux-x64/` — бинарник Basalt v0.10.0; `/opt/basalt/` — Basalt v0.5.7+PR;
- `/srv/llm/models/muse/` — Muse UD-Q3_K_XL + mmproj Q4_K_M; `/mnt/ai/llm-models/bench-v2/muse-gsq/` — Muse GSQ-RCO IQ3_XXS/IQ3_S + DFlash-2 Q4_K + mmproj Q8_0;
- `/mnt/ai/llm-models/bench-v2/inkling-community/` — community GGUF Inkling + DSpark/mmproj;
- `/srv/llm/models/gguf/` — Inkling UD-Q4_K_XL + mmproj-F16.

## 2. Запуск движка модели

Все движки слушают `127.0.0.1:18082` (OpenAI-совместимый API), одна модель за раз. На стенде движки запускались systemd-юнитом `qwen-stage1-inference.service` с drop-in'ом, сгенерированным из каталога; вручную достаточно запустить процесс в своём cgroup с лимитами памяти из [parameters.md](parameters.md#параметры-запуска-по-прогонам).

### NInfer (прогоны 1–3, 5–7, 19)

Обёртка `harness/engines/ninfer-qwen4-serve.sh` добавляет `--vision --default-reasoning-effort max --api-key <token>`; токен сервиса — приватный файл (на стенде `anton-llm/data/inference-key`).

```bash
# Пример: Q8-BF16 (прогон 1)
ninfer-qwen4-serve.sh /srv/llm/models/qwen4-35b-a3b-q8_0/Qwen4-35B-A3B-Q8_0-ninfer-v3.ninfer \
  --ngram-table /srv/llm/models/qwen4-35b-a3b-q8_0/Qwen4-35B-A3B-ngram-table-BF16-ninfer-v3.ninfer \
  --model-id qwen4-35b-a3b --host 127.0.0.1 --port 18082 --max-context 262144 \
  --kv-dtype int8 --expert-residency host --ngram-residency disk \
  --spec mtp --draft-tokens 3
```

Отличия прогонов — только `--ngram-table` и `--ngram-residency` (`ram`/`disk`), см. [parameters.md](parameters.md#ключевые-флаги-ninfer-из-команд-каталога). Окружение: `LD_LIBRARY_PATH=<ninfer>/backends/cuda13`, `CUDA_VISIBLE_DEVICES=0`, `HOME=/srv/llm/qwen4/home`; cgroup `MemoryHigh`/`MemoryMax` — по таблице.

### Basalt (прогоны 4, 9, 12)

```bash
# Qwen4 NVFP4 (прогон 4)
/srv/llm/models/basalt-v0.10.0-linux-x64/bin/basalt serve \
  --config /srv/llm/basalt/basalt_config_qwen4.json --host 127.0.0.1 --port 18082
# Mistral 5 Nano (прогон 9)
.../bin/basalt serve --config /srv/llm/basalt/basalt_config_mistral.json --host 127.0.0.1 --port 18082
# Inkling 2 Mini (прогон 12; Basalt v0.5.7+PR)
/opt/basalt/bin/basalt serve --config /srv/llm/basalt/basalt_config.json --host 127.0.0.1 --port 18082
```

Конфиги — в `harness/engines/basalt/` (kv, max-context, spec, vision, reasoning-effort, expert-profile). `LD_LIBRARY_PATH` — cuda13-бэкенды NInfer-пакета, `HOME=/srv/llm/basalt/home`.

### llama.cpp (прогоны 8, 10, 11, 13–18)

Общий шаблон (собирается из каталога; `--reasoning-effort xhigh` добавляет обёртка `harness/engines/llama-b13604-muse-serve.sh`):

```bash
llama-server --model <weights.gguf> \
  --mmproj <mmproj.gguf> --no-mmproj-offload \            # vision на CPU (для GSQ/Inkling)
  -md <drafter.gguf> --spec-draft-ngl all \
  --spec-type <draft-dflash|draft-dspark> --spec-draft-n-max <N> \
  [--n-cpu-moe <K>] [--load-mode none] [-t <threads>] \
  --ctx-size <C> --gpu-layers <L> --cache-type-k <K> --cache-type-v <V> \
  --flash-attn on --batch-size <B> --ubatch-size <U> --parallel 1 \
  --host 127.0.0.1 --port 18082 --no-webui --metrics --jinja \
  --reasoning-budget 2048 --alias <model-id> --cache-ram 0 --api-key-file <token>
```

Точные значения по прогонам — в [parameters.md](parameters.md#параметры-запуска-по-прогонам) и `harness/models.json`. Примеры драфтеров: Muse GSQ — `draft-dflash`, 15 драфтов (DFlash-2 Q4_K); Inkling с DSpark — `draft-dspark`, 3 драфта (DSpark Q8_0). Прогон 13 (Unsloth) — бинарник `llama-unsloth-b12588/llama-server`, `--n-cpu-moe 24 -t 8`, без драфтера.

## 3. Ingress моделей

Тестовый DSH ходит не напрямую в движок, а через ingress `anton-llm` (закрытый проект): `127.0.0.1:18081/v1` (OpenAI-совместимый, с логом запросов) → движок `127.0.0.1:18082`. Чтобы повторить запуски на другом стеке, аналог должен предоставлять:

1. OpenAI-совместимый endpoint на `127.0.0.1:18081` с лимитом `max_tokens` (на стенде — 65536) и заголовком `Authorization: Bearer local`;
2. лог каждого запроса (id, status `completed|failed|rejected|cancelled`, started_at/ended_at, метрики: `inputTokens`, `outputTokens`, `cachedTokens`, `firstTokenMs`, `durationMs`, `model`) — `collect.py` считает из него скорости; на стенде это SQLite `data/state.sqlite3`, таблица `requests`;
3. управление загрузкой: unload → select → load до `READY` (на стенде — widget API `127.0.0.1:3391`, `harness`-скрипт `load_model.py` из проекта; в репозиторий не входит) и `/status` с данными `nvidia-smi` для VRAM-метрик;
4. cgroup движка с предсказуемым именем для `memory.peak` (на стенде — `qwen-stage1-inference.service`).

Загрузка/переключение моделей на стенде: `load_model.py <model-id>` (unload текущей → select → load, ожидание `READY`, таймауты 300/60/900 с).

## 4. Промпт и референсы

Один и тот же one-shot промпт для всех прогонов — [harness/prompt.md](harness/prompt.md). Референсы — [harness/references/](harness/references/): `store_plan.png`, `store.glb`, `store_model_preview.png`, `reference_text.md`. `new_instance.py` копирует их в workspace теста; модель получает их как vision-вход или текстовый fallback.

## 5. Чистый DSH-инстанс

1. Установите DSH: `npm install @deepseek-ai/dsh@0.3.0-rc.4` в каталог рантаймов (на стенде — `runtimes/dsh-npm-0.3.0-rc.4/node_modules/@deepseek-ai/dsh`).
2. Подготовьте home/workspace: `python3 harness/new_instance.py <slug> <model-id>` — создаст `homes/<slug>/overlay.yml` из `harness/overlay.template.yml` с подменой модели и `workspaces/<slug>/references/`. Для `deepseek-flash` подставляется провайдер `deepseek-official` и приватный `.credentials.yaml` с `DEEPSEEK_API_KEY` (ключ берётся из своего секретного файла; в overlay не попадает).
3. Overlay фиксирует: провайдер `anton-local-bench` → `http://127.0.0.1:18081/v1`, `contextWindow: 262144`, `maxRequestImages: 16`, `input: [text, image]` (у `inkling-basalt` — только `[text]`), trusted hosts.

## 6. Запуск тестового DSH

На стенде тестовый DSH lived в systemd user-юните `dsh-bench-test@<slug>.service`:

1. Установите `harness/service/dsh-bench-test@.service` в `~/.config/systemd/user/`, а `harness/service/dsh-bench-test.sh` — в каталог рантаймов (пути внутри — см. раздел «Замена путей»).
2. Подготовьте приватный env-файл прокси (на стенде `runtimes/dsh-bench-test.env`, режим 0600): `HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`/`no_proxy` — без значений репозитория.
3. `harness/start_dsh.sh <slug>` — стартует юнит через `busctl --user`, ждёт в журнале URL вида `http://192.168.10.120:3110/?token=***` и пишет его в `homes/<slug>/host-access.txt`.

Юнит дополнительно: поднимает `local_auth_proxy.py` на `127.0.0.1:41000` (auth-форвардинг для CfT), запускает `telemetry_logger.py <slug> 5` в своём cgroup, кладёт обёртку `google-chrome` (CfT) в `PATH` и стартует:

```bash
env DSH_HOME=<homes/slug> node <dsh>/lib/bin.js \
  --profile web --patch <homes/slug>/overlay.yml --host <IP-стенда> --port 3110 --no-open
```

Без systemd то же самое можно запустить вручную из этих команд (порядок: окружение прокси, auth-прокси, телеметрия, затем node). Порт 3110 должен быть свободен — одновременно живёт только один тестовый DSH.

## 7. Прогон сессии

```bash
python3 harness/drive.py <slug> create   # session/create: cwd=workspace, agentPreset=standard
python3 harness/drive.py <slug> prompt   # session/prompt: prompt.md, mode=queue, TZ Europe/Moscow
python3 harness/drive.py <slug> wait     # опрос session/state до конца хода (макс. 14400 с)
```

`create` проверяет, что preset действительно `standard`. Критерий успешности прогона — `store/index.html` и `store/REPORT.md` в workspace и завершённый ход.

## 8. Сбор метрик

```bash
python3 harness/collect.py <slug> <model-id> <короткое-имя>
```

Собирает из session-лога DSH (`session.v4.jsonl.zstd`), лога ingress и телеметрии: `metrics.json` (статус, wall, вызовы, токены, decode/prefill tok/s, tool calls, суммаризации, VRAM/RAM), `session-summary.json`, `final-answer.md`. Дополнительно на стенде использовался `snapshot.py <slug> <label>` — снимок памяти/GPU и операций загрузки (`memory-after.json`).

## 9. Остановка

`harness/stop_dsh.sh <slug>` — останавливает юнит и ждёт освобождения порта 3110. Телеметрия в cgroup юнита останавливается вместе с ним. Home и workspace сохраняются для отчётности.

## 10. Правила серии

- Один прогон за раз; следующая модель — только после остановки DSH и выгрузки текущей.
- Контекст 262144; модели с меньшим максимумом в чистый тест не допускаются (правило после 2026-12-23).
- Порог отсечения: средняя скорость < 50 tok/s — прогон останавливается и повторно не запускается.
- Q8-BF16-валид: `maxRequestImages: 16` и `compaction-basic.maxTokens: 32768` (иначе 413/422 на ранних версиях ingress).
- DeepSeek Flash запускается отдельно с `reasoningEffort: low`; его тайминги считаются по стрим-событиям DSH, а не по логу ingress.

## Замена путей

Скрипты `harness/` — аутентичные артефакты стенда; внутри зашиты абсолютные пути исходной машины. Перед использованием замените:

| Файл | Что заменить |
|---|---|
| `new_instance.py`, `drive.py`, `collect.py`, `snapshot.py`, `telemetry_logger.py` | `ROOT`/`BENCH` (каталог проекта и `model-bench-v2`), путь к `data/state.sqlite3`, путь к cgroup движка, путь к секретам DeepSeek |
| `start_dsh.sh`, `stop_dsh.sh` | корень проекта, путь к `homes/`, IP хоста в regex URL (`192.168.10.120`) |
| `service/dsh-bench-test.sh` | `root`, путь к DSH-рантайму, файл ключа DeepSeek, env-файл прокси, пути `bin/`, `local_auth_proxy.py`, `telemetry_logger.py` |
| `engines/ninfer-qwen4-serve.sh` | каталог NInfer, файл ключа сервиса |
| `engines/llama-b13604-muse-serve.sh` | каталоги llama.cpp b13604 и CUDA 12.8 runtime |
| `chrome/google-chrome` | путь к Chrome for Testing, порт auth-прокси |
| `local_auth_proxy.py` | путь к лог-файлу; upstream берётся из `HTTPS_PROXY`/`HTTP_PROXY` |
| `overlay.template.yml` | `baseURL` ingress, `trustedHosts` (host:port тестового DSH) |

## Ограничения повтора

- Числы стенда (NInfer-all, Basalt, community-паки Muse/Inkling) могут отличаться от публичных сборок; зафиксированы версии и хеши в каталоге (`harness/models.json`, `source.repo`/`sha256` где указаны).
- Скорости зависят от того же железа: повтор на другой GPU/RAM даст другие абсолютные значения; методика (формулы, окно замера, телеметрия) переносится полностью.
- DeepSeek Flash — удалённый API: воспроизведите только при наличии своего ключа; модель `deepseek-flash` (V4.1-Flash-1214) может измениться.
