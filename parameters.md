# Параметры запусков

Собранные параметры всех 20 запусков и методика, по которой они выполнялись. Источники: каталог моделей стенда `anton-llm` (`src/models.mjs`), сводка `SUMMARY.md`, `test-config.json` каждого прогона, конфиги движков (`/srv/llm/basalt/*.json`) и overlay-шаблон тестового DSH. Пошаговая инструкция — в [reproduce.md](reproduce.md), сами скрипты — в [harness/](harness/).

## Стенд

| Компонент | Значение |
|---|---|
| CPU | Intel Core i7 12-го поколения |
| RAM | 64 ГБ DDR5 |
| GPU | NVIDIA GeForce RTX 5060 Ti 16 ГБ (sm_120) |
| SSD | 500 ГБ |
| ОС | Ubuntu 24.04.4 LTS, ядро 6.17.0-1033-oem |
| Драйвер NVIDIA | 615.71.09 (open kernel module; версия на момент сборки справки) |
| Node.js | v24.22.3 (версия на стенде) |
| Python | 3.x (zstd, PyYAML для `new_instance.py` с DeepSeek) |
| Хост в LAN | 192.168.10.120 (тестовый DSH слушал `192.168.10.120:3110`) |

## ПО и движки

| Компонент | Версия / источник |
|---|---|
| DSH (оболочка агента) | `@deepseek-ai/dsh@0.3.0-rc.4` из npm; профиль `web`, агент preset `standard` |
| NInfer-all | 2026-12-17.4, сборка `7bc7a20de293`, CUDA 13.4 (`ninfer-serve`) |
| Basalt | v0.10.0 (Qwen4 NVFP4, Mistral 5 Nano); v0.5.7 + PR-набор, ветка `inkling2-5080-setup` (`/opt/basalt`, Inkling 2 Mini) |
| llama.cpp | b13604 (CUDA 12.8 runtime; Muse GSQ-RCO, Inkling community-варианты); b12588-mix, форк unsloth (Inkling UD-Q4_K_XL, looped-архитектура) |
| Ingress моделей | `anton-llm` v0.1.14 (закрытый проект): OpenAI-совместимый прокси `127.0.0.1:18081` → движок `127.0.0.1:18082`; widget/control API `127.0.0.1:3391`; лог запросов в `data/state.sqlite3` |
| Headless Chrome | Chrome for Testing 159.0.8154.112 (Linux x64) |
| Внешняя сеть | аутентифицированный HTTP-прокси через env `HTTP_PROXY`/`HTTPS_PROXY`/`NO_PROXY` (значения не публикуются) |

Все движки слушают только `127.0.0.1:18082`, модель в движке одна за раз; параллельные прогоны запрещались.

## Параметры DSH-сессии (одинаковы для всех прогонов)

- Чистый `DSH_HOME` и workspace на каждый тест; пресет агента `standard` без плагинов, памяти и персон; сессия одна на модель.
- Провайдер `anton-local-bench`: `api: openai-completions`, `baseURL: http://127.0.0.1:18081/v1`, `Authorization: Bearer local`.
- Контекст: `contextWindow: 262144` (256K) для всех прогонов после правила от 2026-12-23; модели с меньшим максимумом (Muse UD-Q3_K_XL 128K и т.п.) в чистый тест не допускались.
- `maxTokens` по моделям: 8192 — Q8-BF16, Q8-RAM, Q4M-Host, IQ4-RAM, FlashNext, Muse UD-Q3_K_XL; 32768 — NVFP4-Basalt, IQ4-BF16(-SSD), Mistral 5 Nano, Muse GSQ IQ3_XXS/IQ3_S, все Inkling, DeepSeek Flash.
- `input: [text, image]`, `maxRequestImages: 16` (лимит ingress-прокси). У Inkling 2 Mini · Basalt — только `[text]` (в пакете нет mmproj, vision отключён).
- `reasoningEfforts: false` на уровне провайдера: DSH не передаёт reasoning effort; уровень задаётся движком — NInfer `--default-reasoning-effort max`, llama.cpp (обёртка Muse) `--reasoning-effort xhigh`, Basalt `reasoning-effort: max` в конфиге. Исключение — DeepSeek Flash: `reasoningEffort: low` (смысл замера №20).
- Суммаризация: `compaction-basic`; на момент прогона Q8-BF16 `maxTokens` был исправлен 65536 → 32768 (иначе 422 `invalid_output_limit`); позже ingress-прокси стал принимать до 65536 и override убрали (см. `harness/overlay.template.yml`).
- Промпт: один и тот же one-shot — [harness/prompt.md](harness/prompt.md) (интерактивный 3D-магазин на Three.js одним HTML-файлом); референсы — [harness/references/](harness/references/) (`store_plan.png`, `store.glb`, `store_model_preview.png`, `reference_text.md`), копируются в workspace каждого теста.
- Запрос в сессию: `session/prompt`, `mode: queue`, `clientTimeZone: Europe/Moscow`; ожидание завершения — `session/state` до `running=false`.
- Уровень размышления в промпте — максимальный («не экономь на анализе»).

## Measurement-параметры

- Телеметрия: `harness/telemetry_logger.py`, интервал 5 с, живёт в cgroup тестового DSH: CPU `coretemp`, температура DIMM `spd5118`, GPU через `/status` контроллера (`nvidia-smi`), RAM через `/proc/meminfo` и cgroup движка.
- RAM в таблицах — пик cgroup (`memory.peak`) юнита `qwen-stage1-inference.service` (в нём работает движок). Для строки 1 (Q8-BF16) телеметрия не велась: взято из `memory-after.json`.
- VRAM (пик/всего) — `nvidia-smi` через `/status` контроллера; «всего» — полный объём карты.
- Скорости: `Decode tok/s = Σ outputTokens / Σ (durationMs − firstTokenMs)`, `Prefill tok/s = Σ (inputTokens − cachedTokens) / Σ firstTokenMs` — по завершённым запросам в логе ingress (`data/state.sqlite3`), за окно старта теста. Для DeepSeek Flash тайминги взяты из timestamp'ов стрим-событий DSH (TTFT включает сеть/очередь).
- `Время, с` — wall-clock от отправки промпта до конца хода, включая инструменты и суммаризацию.
- Headless Chrome в тестах: CfT через локальный auth-прокси `127.0.0.1:41000` (`harness/local_auth_proxy.py`), т.к. установленный Google Chrome с managed PAC-политикой игнорирует `--proxy-server`.

## Модели и файлы весов

| № | Прогон | ID модели | Движок | Файл весов (источник) | Размер, ГиБ | Итог |
|---:|---|---|---|---|---:|---|
| 1 | Q8-BF16 | `qwen4-35b-a3b-q8` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-Q8_0-NInfer-all` · `Qwen4-35B-A3B-Q8_0-ninfer-v3.ninfer` + BF16 n-gram таблица (SSD) | 36,7 | протестирована |
| 2 | Q8-RAM | `qwen4-35b-a3b-q8-ram` | NInfer-all 2026-12-17.4 | тот же `.ninfer` + Q8_0 n-gram таблица (RAM) | 36,7 | протестирована |
| 3 | Q4M-Host | `qwen4-35b-a3b-q4m-host` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-UD-Q4_K_M-NInfer-all` + Q8_0 n-gram (RAM) | 23,1 | протестирована |
| 4 | NVFP4-Basalt | `qwen4-35b-a3b-nvfp4-basalt` | Basalt v0.10.0 | `jesdga/Qwen4-35B-A3B-Basalt` · `Qwen4-35B-A3B-NVFP4.basalt` | 32,0 | протестирована |
| 5 | IQ4-RAM | `qwen4-35b-a3b-iq4-ram` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-UD-IQ4_XS-NInfer-all` + IQ4_NL n-gram (RAM) | 20,2 | протестирована |
| 6 | IQ4-BF16-SSD | `qwen4-35b-a3b-iq4-bf16-ssd` | NInfer-all 2026-12-17.4 | тот же UD-IQ4_XS + BF16 n-gram таблица (SSD) | 20,2 | протестирована |
| 7 | FlashNext | `qwen3.8-flash-next-q2` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen3.8-Flash-Next-GSQ-RCO-Q2_0-NInfer-all` + IQ4_NL n-gram (SSD) | 38,2 | протестирована |
| 8 | Muse Glimmer 1.5 | `muse-glimmer-1.5` | llama.cpp b13604 | `unsloth/Muse-Glimmer-1.5-30B-GGUF` · `Muse-Glimmer-1.5-30B-UD-Q3_K_XL.gguf` + mmproj Q4_K_M | 13,1 | остановлен |
| 9 | Mistral 5 Nano | `mistral-5-nano` | Basalt v0.10.0 | `jesdga/Mistral-5-Nano-Basalt` · `Mistral-5-Nano-Preview-MXFP4.basalt` | 55,1 | протестирована |
| 10 | Muse GSQ IQ3_XXS | `muse-glimmer-1.5-gsq-iq3-xxs` | llama.cpp b13604 | `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF@50d3ef7` · IQ3_XXS + DFlash-2 Q4_K + mmproj Q8_0 | 11,8 | протестирована |
| 11 | Muse GSQ IQ3_S | `muse-glimmer-1.5-gsq-iq3-s` | llama.cpp b13604 | тот же пак · IQ3_S + DFlash-2 Q4_K + mmproj Q8_0 | 12,5 | протестирована |
| 12 | Inkling 2 Mini | `inkling-basalt` | Basalt v0.5.7 + PR | `jesdga/Inkling-2-Mini-Basalt` · `Inkling-2-Mini-NVFP4-MX8.basalt` | 18,3 | протестирована |
| 13 | Inkling Unsloth | `inkling-unsloth-ud-q4-k-xl` | llama.cpp b12588-mix | `unsloth/Inkling-2-Mini-GGUF` · `Inkling-2-Mini-UD-Q4_K_XL.gguf` | 16,4 | остановлен |
| 14 | Inkling AtomicChat | `inkling-atomic-ad-q4-k` | llama.cpp b13604 + DSpark | `AtomicChat/Inkling-2-Mini-GGUF` · AD-Q4_K + DSpark Q8_0 | 15,4 | протестирована |
| 15 | Inkling GSQ IQ4_XS | `inkling-gsq-iq4-xs` | llama.cpp b13604 + DSpark | `abenzerps/Inkling-2-Mini-GSQ-RCO-GGUF` · IQ4_XS + DSpark Q8_0 | 12,6 | остановлен |
| 16 | Inkling GSQ IQ3_XS | `inkling-gsq-iq3-xs` | llama.cpp b13604 + DSpark | `abenzerps/Inkling-2-Mini-GSQ-RCO-GGUF` · IQ3_XS + DSpark Q8_0 | 10,8 | протестирована |
| 17 | Inkling drofn | `inkling-drofn-128k` | llama.cpp b13604 | `drofn/Inkling-2-Mini-16GB-GGUF` · `Inkling-2-Mini-16GB-128K.gguf` | 12,5 | протестирована |
| 18 | Inkling GSQ IQ4_XS (q4) | `inkling-gsq-iq4-xs-q4-128k` | llama.cpp b13604 + DSpark | `abenzerps/Inkling-2-Mini-GSQ-RCO-GGUF` · IQ4_XS + DSpark Q8_0, q4 KV | 12,7 | протестирована |
| 19 | IQ4-BF16 | `qwen4-35b-a3b-iq4-bf16` | NInfer-all 2026-12-17.4 | UD-IQ4_XS + BF16 n-gram таблица (RAM) | 20,2 | не хватает памяти |
| 20 | DeepSeek Flash (low) | `deepseek-flash` | DeepSeek API | удалённый API `deepseek-official` · V4.1-Flash-1214, reasoning low | — | протестирована |

Лицензии пакетов: apache-2.0 (всё, кроме Mistral 5 Nano — other, и FlashNext — qwen-community-license-1.0).

## Параметры запуска по прогонам

Общие для всех llama.cpp-прогонов флаги (`llama-server`): `--parallel 1 --host 127.0.0.1 --port 18082 --no-webui --metrics --jinja --reasoning-budget 2048 --alias <id> --cache-ram 0 --api-key-file <token>`; обёртка Muse добавляет `--reasoning-effort xhigh`. У NInfer-прогонов движок запускается через `harness/engines/ninfer-qwen4-serve.sh`, который добавляет `--vision --default-reasoning-effort max --api-key <token>`.

| № | Прогон | Контекст | maxTokens | Слоёв GPU | Батч/микробатч | KV-кэш | Ускорение | Vision | cgroup RAM High/Max |
|---:|---|---:|---:|---:|---|---|---|---|---|
| 1 | Q8-BF16 | 262144 | 8192 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 52G/58G |
| 2 | Q8-RAM | 262144 | 8192 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 56G/58G |
| 3 | Q4M-Host | 262144 | 8192 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 48G/54G |
| 4 | NVFP4-Basalt | 262144 | 32768 | 99* | 512/64 | int8/int8 | DFlash 2 + MTP (spec 8) | dynamic→gpu | 40G/48G |
| 5 | IQ4-RAM | 262144 | 8192 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 36G/42G |
| 6 | IQ4-BF16-SSD | 262144 | 32768 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 48G/54G |
| 7 | FlashNext | 262144 | 8192 | 99* | 512/64 | bf16/bf16 | DFlash 2 (4 драфта, до 7) + MTP | gpu (нативный) | 48G/54G |
| 8 | Muse UD-Q3_K_XL | 131072 | 8192 | 30/52 | 512/512 | q8_0/q8_0 | без драфтера | gpu (mmproj) | — |
| 9 | Mistral 5 Nano | 262144 | 32768 | 99* | 512/64 | int8/int8 | MTP 4 (spec 4) | dynamic→gpu | 56G/60G |
| 10 | Muse GSQ IQ3_XXS | 262144 | 32768 | all (52) | 512/512 | q8_0/q8_0 | DFlash-2 Q4_K, 15 драфтов | cpu (mmproj) | — |
| 11 | Muse GSQ IQ3_S | 262144 | 32768 | all (52) | 512/512 | q8_0/q8_0 | DFlash-2 Q4_K, 15 драфтов | cpu (mmproj) | — |
| 12 | Inkling 2 Mini · Basalt | 262144 | 32768 | 99* | 512/64 | fp8/fp8 | DSpark встроен (spec 8) | off | — |
| 13 | Inkling Unsloth | 131072 | 32768 | 99* | 2048/64 | q8_0/q8_0 | без DSpark (shape mismatch) | cpu (mmproj) | — |
| 14 | Inkling AtomicChat | 131072 | 32768 | 99* | 512/64 | q8_0/q8_0 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — |
| 15 | Inkling GSQ IQ4_XS | 262144 | 32768 | 99* | 2048/64 | q8_0/q8_0 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — |
| 16 | Inkling GSQ IQ3_XS | 131072 | 32768 | all | 2048/32 | q8_0/q8_0 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — |
| 17 | Inkling drofn | 131072 | 32768 | all | 2048/32 | q8_0/q8_0 | без драфтера | cpu (mmproj) | — |
| 18 | Inkling GSQ IQ4_XS (q4) | 131072 | 32768 | all | 2048/32 | q4_0/q4_0 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — |
| 19 | IQ4-BF16 | 262144 | 32768 | 99* | 512/64 | int8/int8 | MTP 3 | gpu (нативный) | 56G/58G |
| 20 | DeepSeek Flash (low) | 262144 | 32768 | — | — | — | удалённый API | text/image (API) | — |

\* У NInfer- и Basalt-строк `Слоёв на видеокарте`/`Батч` — значения профиля каталога, а не параметры командной строки: эти движки раскладку задают сами. NInfer запускался с `--expert-residency host` (эксперты в pinned RAM).

Дополнительные флаги llama.cpp-вариантов: `--n-cpu-moe 8` (AtomicChat, фактический прогон), `--n-cpu-moe 24 -t 8` (Unsloth b12588-mix, фактический прогон: все 24 слоя MoE на CPU; в каталоге записан неподтверждённый вариант ретеста `--n-cpu-moe 12 --load-mode none -t 16`, он не запускался), `--spec-type draft-dspark --spec-draft-n-max 3 -md <dspark.gguf> --spec-draft-ngl all` (DSpark-варианты), `--mmproj <file> --no-mmproj-offload` (vision на CPU).

### Ключевые флаги NInfer (из команд каталога)

- Q8-BF16: `--max-context 262144 --kv-dtype int8 --expert-residency host --ngram-residency disk --spec mtp --draft-tokens 3`
- Q8-RAM: то же, `--ngram-residency ram` (таблица Q8_0 в RAM)
- Q4M-Host: `--ngram-residency ram` (Q8_0 таблица), веса UD-Q4_K_M
- IQ4-RAM: `--ngram-residency ram` (IQ4_NL таблица), веса UD-IQ4_XS
- IQ4-BF16 / IQ4-BF16-SSD: веса UD-IQ4_XS, `--ngram-residency ram` / `disk` (BF16 таблица 38,15 ГиБ)
- FlashNext: `--max-context 262144 --expert-residency host --ngram-residency disk --spec dflash2 --draft-tokens 4` (IQ4_NL таблица 26,92 ГиБ с SSD)

### Конфиги Basalt

- Qwen4 NVFP4 (`basalt_config_qwen4.json`): `kv: int8`, `max-context: 262144`, `fit-max-tokens: true`, `vision: dynamic`, `reasoning-effort: max`; engine: `spec: 8` (DFlash 2 + MTP), `ple-io: ram` (IQ4_NL n-gram 10,73 ГиБ в RAM), профиль `qwen4exp-40x256.prof`.
- Mistral 5 Nano (`basalt_config_mistral.json`): `kv: int8`, `max-context: 262144`, `vision: dynamic`, `reasoning-effort: max`; engine: `spec: 4` (MTP).
- Inkling 2 Mini (`basalt_config.json`, Basalt v0.5.7+PR): `kv: fp8`, `max-context: 262144`, `fit-max-tokens: true`; engine: `spec: 8` (DSpark), профиль `inkling2-24x128.prof`.

## Остановленные и неудачные прогоны

- №8 Muse UD-Q3_K_XL: 128K < 256K и 5,36–5,47 tok/s (22 из 52 слоёв на CPU, без DFlash) — остановлен, заменён на GSQ-RCO IQ3_XXS + DFlash-2.
- №13 Inkling Unsloth: DSpark-драфтер несовместим с b12588 (shape mismatch joint_proj 5120 vs 2816), 24 слоя MoE на CPU, 19,02 tok/s < 50 — остановлен, повторно не запускался.
- №15 Inkling GSQ IQ4_XS (256K, эксперты в RAM): 23,5 tok/s — ниже порога 50 tok/s, полный тест не запускался.
- №19 IQ4-BF16 (RAM): NInfer отказался разместить BF16 n-gram таблицу 38,15 ГиБ — не хватило 3,55 ГиБ host memory; повторён как №6 с таблицей на SSD (`--ngram-residency disk`).
- Порог отсечения (правило после 2026-12-23): средняя скорость < 50 tok/s — прогон останавливается и больше не повторяется.

## Примечания к воспроизводимости

- Числа в отчётах получены из session-логов DSH (`session.v4.jsonl.zstd`) и лога запросов ingress; формулы — в разделе «Measurement-параметры» и в [results/full-results.md](results/full-results.md).
- Служебные токены и ключи (API-ключ DeepSeek, ключ прокси, ключи сервисов) в репозиторий не включены; в пайплайне они передаются только через env/приватные файлы.
- Абсолютные пути внутри скриптов `harness/` — пути исходного стенда; для другого хоста их нужно заменить (список — в [reproduce.md](reproduce.md)).
