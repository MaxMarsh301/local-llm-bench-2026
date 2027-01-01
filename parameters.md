# Параметры запусков

Конкретные параметры и настройки 15 успешно протестированных локальных запусков (номера 1–7, 9–12, 14, 16–18 полной серии). DeepSeek Flash (low) сюда не входит: это сравнение с удалённым API, а не локальный запуск. Полный список прогонов, включая остановленные и неудачные, — в [results/full-results.md](results/full-results.md).

Источники: каталог моделей стенда (`anton-llm/src/models.mjs`, снапшот bench-периода), сводка `SUMMARY.md`, `test-config.json` каждого прогона, конфиги движков Basalt и overlay-шаблон тестового DSH. Скрипты прогонов — в [harness/](harness/).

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
| Хост в LAN | 192.168.10.120 (тестовый DSH слушал `192.168.10.120:3110`) |

## ПО и движки

| Компонент | Версия |
|---|---|
| DSH (оболочка агента) | `@deepseek-ai/dsh@0.3.0-rc.4` из npm; профиль `web`, агент preset `standard` |
| NInfer-all | 2026-12-17.4, сборка `7bc7a20de293`, CUDA 13.4 (`ninfer-serve`) |
| Basalt | v0.10.0 (Qwen4 NVFP4, Mistral 5 Nano); v0.5.7 + PR-набор, ветка `inkling2-5080-setup` (`/opt/basalt`, Inkling 2 Mini) |
| llama.cpp | b13604 (CUDA 12.8 runtime; Muse GSQ-RCO, Inkling community-варианты); b12588-mix, форк unsloth (Inkling UD-Q4_K_XL, looped-архитектура) |
| Ingress моделей | `anton-llm` v0.1.14 (закрытый проект): OpenAI-совместимый прокси `127.0.0.1:18081` → движок `127.0.0.1:18082`; widget/control API `127.0.0.1:3391`; лог запросов в `data/state.sqlite3` |
| Headless Chrome | Chrome for Testing 159.0.8154.112 (Linux x64) |

Все движки слушают только `127.0.0.1:18082`, модель в движке одна за раз; прогоны выполнялись строго по одному.

## Параметры DSH-сессии (одинаковы для всех прогонов)

- Чистый `DSH_HOME` и workspace на каждый тест; пресет агента `standard` без плагинов, памяти и персон; сессия одна на модель.
- Провайдер `anton-local-bench`: `api: openai-completions`, `baseURL: http://127.0.0.1:18081/v1`, `Authorization: Bearer local`.
- Контекст: `contextWindow: 262144` (256K) — правило после 2026-12-23; в таблице ниже для двух Inkling-вариантов стоит 128K, потому что это максимум соответствующих сборок.
- `maxTokens` по моделям — в таблице «Настройки запуска».
- `input: [text, image]`, `maxRequestImages: 16` (лимит ingress-прокси). У Inkling 2 Mini · Basalt — только `[text]` (в пакете нет mmproj, vision отключён).
- `reasoningEfforts: false` на уровне провайдера: DSH не передаёт reasoning effort; уровень задаётся движком — NInfer `--default-reasoning-effort max`, llama.cpp (обёртка Muse) `--reasoning-effort xhigh`, Basalt `reasoning-effort: max` в конфиге.
- Суммаризация: `compaction-basic`; на момент прогона Q8-BF16 `maxTokens` был исправлен 65536 → 32768 (иначе 422 `invalid_output_limit`); позже ingress-прокси стал принимать до 65536 и override убрали (см. `harness/overlay.template.yml`).
- Промпт: один и тот же one-shot — [harness/prompt.md](harness/prompt.md) (интерактивный 3D-магазин на Three.js одним HTML-файлом); референсы — [harness/references/](harness/references/) (`store_plan.png`, `store.glb`, `store_model_preview.png`, `reference_text.md`), копируются в workspace каждого теста.
- Запрос в сессию: `session/prompt`, `mode: queue`, `clientTimeZone: Europe/Moscow`; ожидание завершения — `session/state` до `running=false`. Уровень размышления в промпте — максимальный.

## Measurement-параметры

- Телеметрия: `harness/telemetry_logger.py`, интервал 5 с, живёт в cgroup тестового DSH: CPU `coretemp`, температура DIMM `spd5118`, GPU через `/status` контроллера (`nvidia-smi`), RAM через `/proc/meminfo` и cgroup движка.
- RAM в таблицах результатов — пик cgroup (`memory.peak`) юнита `qwen-stage1-inference.service` (в нём работает движок). Для строки 1 (Q8-BF16) телеметрия не велась: взято из `memory-after.json`.
- VRAM (пик/всего) — `nvidia-smi` через `/status` контроллера; «всего» — полный объём карты.
- Скорости: `Decode tok/s = Σ outputTokens / Σ (durationMs − firstTokenMs)`, `Prefill tok/s = Σ (inputTokens − cachedTokens) / Σ firstTokenMs` — по завершённым запросам в логе ingress (`data/state.sqlite3`), за окно старта теста.
- `Время, с` — wall-clock от отправки промпта до конца хода, включая инструменты и суммаризацию.

## Успешно протестированные модели: файлы весов

| № | Прогон | ID модели | Движок | Файл весов (источник) | Размер, ГиБ |
|---:|---|---|---|---|---:|
| 1 | Q8-BF16 | `qwen4-35b-a3b-q8` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-Q8_0-NInfer-all` · `Qwen4-35B-A3B-Q8_0-ninfer-v3.ninfer` + BF16 n-gram таблица (SSD) | 36,7 |
| 2 | Q8-RAM | `qwen4-35b-a3b-q8-ram` | NInfer-all 2026-12-17.4 | тот же `.ninfer` + Q8_0 n-gram таблица (RAM) | 36,7 |
| 3 | Q4M-Host | `qwen4-35b-a3b-q4m-host` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-UD-Q4_K_M-NInfer-all` + Q8_0 n-gram таблица (RAM) | 23,1 |
| 4 | NVFP4-Basalt | `qwen4-35b-a3b-nvfp4-basalt` | Basalt v0.10.0 | `jesdga/Qwen4-35B-A3B-Basalt` · `Qwen4-35B-A3B-NVFP4.basalt` | 32,0 |
| 5 | IQ4-RAM | `qwen4-35b-a3b-iq4-ram` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen4-35B-A3B-UD-IQ4_XS-NInfer-all` + IQ4_NL n-gram таблица (RAM) | 20,2 |
| 6 | IQ4-BF16-SSD | `qwen4-35b-a3b-iq4-bf16-ssd` | NInfer-all 2026-12-17.4 | тот же UD-IQ4_XS + BF16 n-gram таблица (SSD) | 20,2 |
| 7 | FlashNext | `qwen3.8-flash-next-q2` | NInfer-all 2026-12-17.4 | `WaveCut/Qwen3.8-Flash-Next-GSQ-RCO-Q2_0-NInfer-all` + IQ4_NL n-gram таблица (SSD) | 38,2 |
| 9 | Mistral 5 Nano | `mistral-5-nano` | Basalt v0.10.0 | `jesdga/Mistral-5-Nano-Basalt` · `Mistral-5-Nano-Preview-MXFP4.basalt` | 55,1 |
| 10 | Muse GSQ IQ3_XXS | `muse-glimmer-1.5-gsq-iq3-xxs` | llama.cpp b13604 | `ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF@50d3ef7` · IQ3_XXS + DFlash-2 Q4_K (1,5 ГиБ) + mmproj Q8_0 (1,9 ГиБ) | 11,8 |
| 11 | Muse GSQ IQ3_S | `muse-glimmer-1.5-gsq-iq3-s` | llama.cpp b13604 | тот же пак · IQ3_S + DFlash-2 Q4_K + mmproj Q8_0 | 12,5 |
| 12 | Inkling 2 Mini | `inkling-basalt` | Basalt v0.5.7 + PR | `jesdga/Inkling-2-Mini-Basalt` · `Inkling-2-Mini-NVFP4-MX8.basalt` | 18,3 |
| 14 | Inkling AtomicChat | `inkling-atomic-ad-q4-k` | llama.cpp b13604 + DSpark | `AtomicChat/Inkling-2-Mini-GGUF` · AD-Q4_K + DSpark Q8_0 (0,5 ГиБ) + mmproj F16 | 15,4 |
| 16 | Inkling GSQ IQ3_XS | `inkling-gsq-iq3-xs` | llama.cpp b13604 + DSpark | `abenzerps/Inkling-2-Mini-GSQ-RCO-GGUF` · IQ3_XS + DSpark Q8_0 + mmproj BF16 | 10,8 |
| 17 | Inkling drofn | `inkling-drofn-128k` | llama.cpp b13604 | `drofn/Inkling-2-Mini-16GB-GGUF` · `Inkling-2-Mini-16GB-128K.gguf` + mmproj BF16 | 12,5 |
| 18 | Inkling GSQ IQ4_XS (q4, 128K) | `inkling-gsq-iq4-xs-q4-128k` | llama.cpp b13604 + DSpark | `abenzerps/Inkling-2-Mini-GSQ-RCO-GGUF` · IQ4_XS + DSpark Q8_0, q4 KV | 12,7 |

Лицензии пакетов: apache-2.0, кроме FlashNext — qwen-community-license-1.0.

## Настройки запуска

Общие для всех прогонов: движок слушает `127.0.0.1:18082`; в DSH — контекст из таблицы, `maxRequestImages: 16`, `input: [text, image]` (у строки 12 — `[text]`).

| № | Прогон | Контекст | maxTokens | KV-кэш | Слоёв GPU | Батч/µbatch | Ускорение | Vision | cgroup RAM High/Max | Параметры запуска движка |
|---:|---|---:|---:|---|---:|---|---|---|---|---|
| 1 | Q8-BF16 | 262144 | 8192 | int8/int8 | 99* | 512/64 | MTP 3 | gpu (нативный) | 52G/58G | `--max-context 262144 --kv-dtype int8 --expert-residency host --ngram-residency disk --spec mtp --draft-tokens 3 --model-id qwen4-35b-a3b` |
| 2 | Q8-RAM | 262144 | 8192 | int8/int8 | 99* | 512/64 | MTP 3 | gpu (нативный) | 56G/58G | то же, `--ngram-residency ram` (таблица Q8_0 в RAM) |
| 3 | Q4M-Host | 262144 | 8192 | int8/int8 | 99* | 512/64 | MTP 3 | gpu (нативный) | 48G/54G | то же, веса UD-Q4_K_M, `--ngram-residency ram` (таблица Q8_0) |
| 4 | NVFP4-Basalt | 262144 | 32768 | int8/int8 | 99* | 512/64 | DFlash 2 + MTP | dynamic → gpu | 40G/48G | `basalt serve --config basalt_config_qwen4.json`: `kv int8`, `max-context 262144`, `fit-max-tokens`, `vision dynamic`, `reasoning-effort max`; engine: `spec 8`, `ple-io ram` (IQ4_NL n-gram 10,7 ГиБ в RAM), профиль `qwen4exp-40x256.prof` |
| 5 | IQ4-RAM | 262144 | 8192 | int8/int8 | 99* | 512/64 | MTP 3 | gpu (нативный) | 36G/42G | как №1, веса UD-IQ4_XS, `--ngram-residency ram` (таблица IQ4_NL) |
| 6 | IQ4-BF16-SSD | 262144 | 32768 | int8/int8 | 99* | 512/64 | MTP 3 | gpu (нативный) | 48G/54G | как №1, веса UD-IQ4_XS, `--ngram-residency disk` (BF16 таблица 38,15 ГиБ с SSD) |
| 7 | FlashNext | 262144 | 8192 | bf16/bf16 | 99* | 512/64 | DFlash 2 (4 драфта, до 7) + MTP | gpu (нативный) | 48G/54G | `--max-context 262144 --expert-residency host --ngram-residency disk --spec dflash2 --draft-tokens 4 --model-id qwen3.8-flash-next` (KV bf16 по умолчанию) |
| 9 | Mistral 5 Nano | 262144 | 32768 | int8/int8 | 99* | 512/64 | MTP 4 | dynamic → gpu | 56G/60G | `basalt serve --config basalt_config_mistral.json`: `kv int8`, `max-context 262144`, `vision dynamic`, `reasoning-effort max`; engine: `spec 4` (MTP) |
| 10 | Muse GSQ IQ3_XXS | 262144 | 32768 | q8_0/q8_0 | all (52) | 512/512 | DFlash-2 Q4_K, 15 драфтов | cpu (mmproj) | — | `--ctx-size 262144 --gpu-layers 99 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --batch-size 512 --ubatch-size 512 -md <DFlash-2 Q4_K> --spec-type draft-dflash --spec-draft-n-max 15 --spec-draft-ngl all --mmproj <Q8_0> --no-mmproj-offload` |
| 11 | Muse GSQ IQ3_S | 262144 | 32768 | q8_0/q8_0 | all (52) | 512/512 | DFlash-2 Q4_K, 15 драфтов | cpu (mmproj) | — | как №10, веса IQ3_S |
| 12 | Inkling 2 Mini | 262144 | 32768 | fp8/fp8 | 99* | 512/64 | DSpark встроен | off | — | `basalt serve --config basalt_config.json` (v0.5.7+PR): `kv fp8`, `max-context 262144`, `fit-max-tokens`; engine: `spec 8` (DSpark), профиль `inkling2-24x128.prof` |
| 14 | Inkling AtomicChat | 131072 | 32768 | q8_0/q8_0 | 99* | 512/64 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — | `--ctx-size 131072 --gpu-layers 99 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --batch-size 512 --ubatch-size 64 --n-cpu-moe 8 -t 16 --load-mode none -md <DSpark Q8_0> --spec-type draft-dspark --spec-draft-n-max 3 --spec-draft-ngl all --mmproj <F16> --no-mmproj-offload` |
| 16 | Inkling GSQ IQ3_XS | 131072 | 32768 | q8_0/q8_0 | all | 2048/32 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — | как №14, но `--batch-size 2048 --ubatch-size 32`, all-GPU (без `--n-cpu-moe`), `-t 16 --load-mode none` |
| 17 | Inkling drofn | 131072 | 32768 | q8_0/q8_0 | all | 2048/32 | без драфтера | cpu (mmproj) | — | как №16, без DSpark-флагов, `-t 16 --load-mode none` |
| 18 | Inkling GSQ IQ4_XS (q4) | 131072 | 32768 | q4_0/q4_0 | all | 2048/32 | DSpark Q8_0, 3 драфта | cpu (mmproj) | — | как №16, `--cache-type-k q4_0 --cache-type-v q4_0` |

\* У NInfer- и Basalt-строк слои и батч — значения профиля каталога; эти движки раскладку задают сами. NInfer запускался с `--expert-residency host` (эксперты MoE в pinned RAM).

Общие части запуска, не дублируемые в таблице:

- **NInfer (№ 1–3, 5–7):** бинарник через обёртку `harness/engines/ninfer-qwen4-serve.sh`, она добавляет `--vision --default-reasoning-effort max --api-key <token>`; окружение: `LD_LIBRARY_PATH=<ninfer>/backends/cuda13`, `CUDA_VISIBLE_DEVICES=0`, `HOME=/srv/llm/qwen4/home`, cwd `/srv/llm/qwen4`; cgroup-лимиты — в таблице.
- **Basalt (№ 4, 9, 12):** конфиги — `harness/engines/basalt/`; окружение: `LD_LIBRARY_PATH` — cuda13-бэкенды NInfer-пакета, `HOME=/srv/llm/basalt/home`.
- **llama.cpp (№ 10, 11, 14, 16–18):** общий хвост команды: `--parallel 1 --host 127.0.0.1 --port 18082 --no-webui --metrics --jinja --reasoning-budget 2048 --alias <model-id> --cache-ram 0 --api-key-file <token>`; бинарник b13604 через обёртку `harness/engines/llama-b13604-muse-serve.sh` (CUDA 12.8 runtime), она добавляет `--reasoning-effort xhigh`.

## Примечание

Полные числа по каждому прогону (токены, время, decode/prefill, память, вызовы инструментов) — в [results/full-results.md](results/full-results.md); формулы расчёта — выше, в «Measurement-параметры».
