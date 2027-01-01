# Локальные модели на 16 ГБ VRAM: полные таблицы

Материалы к статье «ТОП-15 вариантов запуска локальных моделей дома» (декабрь 2026).

Стенд: i7 12-го поколения, 64 ГБ DDR5, RTX 5060 Ti 16 ГБ, SSD 500 ГБ. Оболочка — DeepSeek Harness 0.3.0-rc.4; один и тот же промпт, один и тот же 3D-макет магазина. Всего 20 запусков, 15 локальных финалистов и DeepSeek Flash (low) для сравнения.

## Протестированные модели

15 успешно протестированных локальных запусков; номера — как в полной серии. Конкретные параметры и настройки запуска каждой модели — в [parameters.md](parameters.md).

| № | Прогон | Полное название | Движок | Квантование и ускорение | Размер, ГиБ |
| --- | --- | --- | --- | --- | --- |
| 1 | Q8-BF16 | Qwen4 35B-A3B · Q8-BF16 | NInfer-all 2026-12-17.4 | Q8_0 (BF16 dense/MTP), BF16 n-gram SSD; MTP 3 | 36,7 |
| 2 | Q8-RAM | Qwen4 35B-A3B · Q8-RAM | NInfer-all 2026-12-17.4 | Q8_0, Q8_0 n-gram RAM; MTP 3 | 36,7 |
| 3 | Q4M-Host | Qwen4 35B-A3B · Q4M-Host | NInfer-all 2026-12-17.4 | UD-Q4_K_M, Q8_0 n-gram RAM; MTP 3 | 23,1 |
| 4 | NVFP4-Basalt | Qwen4 35B-A3B · NVFP4-Basalt | Basalt v0.10.0 | NVFP4, IQ4_NL n-gram; DFlash 2 + MTP | 32,0 |
| 5 | IQ4-RAM | Qwen4 35B-A3B · IQ4-RAM | NInfer-all 2026-12-17.4 | UD-IQ4_XS, IQ4_NL n-gram RAM; MTP 3 | 20,2 |
| 6 | IQ4-BF16-SSD | Qwen4 35B-A3B · IQ4-BF16 (BF16 n-gram SSD) | NInfer-all 2026-12-17.4 | UD-IQ4_XS, BF16 n-gram SSD; MTP 3 | 20,2 |
| 7 | FlashNext | Qwen3.8-Flash-Next | NInfer-all 2026-12-17.4 | GSQ-RCO Q2_0 (125B / 6B active), IQ4_NL SSD; DFlash 2 (4→7) + MTP | 38,2 |
| 9 | Mistral 5 Nano | Mistral 5 Nano | Basalt v0.10.0 | MXFP4 (95B A7B); MTP 4 | 55,1 |
| 10 | Muse Glimmer 1.5 IQ3_XXS | Muse Glimmer 1.5 · IQ3_XXS | llama.cpp b13604 | GSQ-RCO IQ3_XXS (+ vision); DFlash-2 Q4_K, 15 драфтов | 11,8 |
| 11 | Muse Glimmer 1.5 IQ3_S | Muse Glimmer 1.5 · IQ3_S | llama.cpp b13604 | GSQ-RCO IQ3_S (+ vision); DFlash-2 Q4_K, 15 драфтов | 12,5 |
| 12 | Inkling 2 Mini | Inkling 2 Mini · Basalt | Basalt v0.5.7 + PR | NVFP4 (MXFP8 на последних слоях); DSpark встроен | 18,3 |
| 14 | Inkling AtomicChat Q4_K | Inkling 2 Mini · AtomicChat Q4_K | llama.cpp b13604 + DSpark | AD-Q4_K (эксперты в RAM); DSpark Q8_0, 3 драфта | 15,4 |
| 16 | Inkling GSQ IQ3_XS | Inkling 2 Mini · GSQ-RCO IQ3_XS | llama.cpp b13604 + DSpark | IQ3_XS (3,55 bpw), all-GPU; DSpark Q8_0, 3 драфта | 10,8 |
| 17 | Inkling drofn 16GB 128K | Inkling 2 Mini · drofn 16GB 128K | llama.cpp b13604 | NVFP4/IQ mixed 16GB recipe, all-GPU; без драфтера | 12,5 |
| 18 | Inkling GSQ IQ4_XS (q4, 128K) | Inkling 2 Mini · GSQ-RCO IQ4_XS (q4, 128K) | llama.cpp b13604 + DSpark | IQ4_XS (4,15 bpw), all-GPU, q4 KV; DSpark Q8_0, 3 драфта | 12,7 |

## Файлы

Результаты и рейтинги — в каталоге [results/](results/):

- [results/full-results.md](results/full-results.md) — полная сводка по 20 запускам: все колонки, включая параметры запуска, токены, время, память и служебные счётчики.
- [results/top-decoding.md](results/top-decoding.md) — ТОП-15 по скорости декодирования.
- [results/top-time.md](results/top-time.md) — ТОП-15 по полному времени работы.
- [results/top-tokens.md](results/top-tokens.md) — ТОП-15 по количеству токенов.
- [results/top-tool-calls.md](results/top-tool-calls.md) — ТОП-15 по количеству вызовов инструментов.
- [results/top-steps.md](results/top-steps.md) — ТОП-15 по количеству шагов.
- [results/top-compaction.md](results/top-compaction.md) — суммаризация контекста.
- [results/top-han.md](results/top-han.md) — иероглифы Han в рассуждениях и сообщениях.
- [results/csv/](results/csv/) — те же таблицы в CSV (разделитель `;`, десятичная запятая, UTF-8 с BOM). Строка DeepSeek в CSV помечена `API` в колонке «Место», итоговые строки — прочерком.

Параметры прогонов:

- [parameters.md](parameters.md) — конкретные параметры и настройки 15 успешно протестированных запусков: стенд, версии ПО и движков, параметры DSH-сессий, формулы замеров, файлы весов и настройки запуска движка по каждой модели.
- [harness/](harness/) — скрипты прогонов (подготовка инстанса, управление сессией, сбор метрик, телеметрия), overlay-шаблон DSH, промпт, референсы, конфиги движков.
