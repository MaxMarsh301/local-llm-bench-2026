# ТОП-7 по суммаризации

Сортировка — по числу попыток суммаризации контекста; в скобках — успешные/ошибки. `Убрано из контекста` — сумма `shadowedTokenCount` по успешным суммаризациям; `Время суммаризации` — сумма длительностей всех попыток.

| Место | Модель                        | Полное название                            | Движок                    | Квантование и ускорение                                           | Суммаризаций (усп./ошибок) | Убрано из контекста, токенов | Время суммаризации, с |
| ----- | ----------------------------- | ------------------------------------------ | ------------------------- | ----------------------------------------------------------------- | -------------------------- | ---------------------------- | --------------------- |
| 1     | Inkling GSQ IQ4_XS (q4, 128K) | Inkling 2 Mini · GSQ-RCO IQ4_XS (q4, 128K) | llama.cpp b13604 + DSpark | IQ4_XS (4,15 bpw), all-GPU, q4 KV; DSpark Q8_0, 3 драфта          | 10 (7/3)                   | 264 295                      | 1818,2                |
| 2     | Inkling GSQ IQ3_XS            | Inkling 2 Mini · GSQ-RCO IQ3_XS            | llama.cpp b13604 + DSpark | IQ3_XS (3,55 bpw), all-GPU; DSpark Q8_0, 3 драфта                 | 4 (3/1)                    | 112 935                      | 533,0                 |
| 3     | Inkling drofn 16GB 128K       | Inkling 2 Mini · drofn 16GB 128K           | llama.cpp b13604          | NVFP4/IQ mixed 16GB recipe, all-GPU; без драфтера                 | 3 (3/0)                    | 118 570                      | 465,0                 |
| 4     | Inkling AtomicChat Q4_K       | Inkling 2 Mini · AtomicChat Q4_K           | llama.cpp b13604 + DSpark | AD-Q4_K (эксперты в RAM); DSpark Q8_0, 3 драфта                   | 2 (2/0)                    | 67 476                       | 743,3                 |
| 5     | NVFP4-Basalt                  | Qwen4 35B-A3B · NVFP4-Basalt               | Basalt v0.10.0            | NVFP4, IQ4_NL n-gram; DFlash 2 + MTP                              | 1 (1/0)                    | 72 609                       | 30,5                  |
| 6     | FlashNext                     | Qwen3.8-Flash-Next                         | NInfer-all 2026-12-17.4   | GSQ-RCO Q2_0 (125B / 6B active), IQ4_NL SSD; DFlash 2 (4→7) + MTP | 1 (1/0)                    | 64 709                       | 97,8                  |
| 7     | Inkling 2 Mini                | Inkling 2 Mini · Basalt                    | Basalt v0.5.7 + PR        | NVFP4 (MXFP8 на последних слоях); DSpark встроен                  | 1 (1/0)                    | 50 383                       | 97,1                  |
| **—** | **Итого по 15**               | —                                          | —                         | —                                                                 | **22 (18/4)**              | **750 977**                  | **3 785**             |

Полные названия, движки и параметры запуска — в [full-results.md](full-results.md).
