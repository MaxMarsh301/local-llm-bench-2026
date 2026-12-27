# ТОП-15 по количеству шагов (от меньшего к большему)

Сортировка — по возрастанию числа шагов; при равенстве — по возрастанию числа завершённых вызовов, затем по времени.

| Место | Модель                        | Полное название                            | Движок                    | Квантование и ускорение                                           | Шагов в сессии | Вызовов модели | Инструментов | Время, мин |
| ----- | ----------------------------- | ------------------------------------------ | ------------------------- | ----------------------------------------------------------------- | -------------- | -------------- | ------------ | ---------- |
| 1     | Muse Glimmer 1.5 IQ3_XXS      | Muse Glimmer 1.5 · IQ3_XXS                 | llama.cpp b13604          | GSQ-RCO IQ3_XXS (+ vision); DFlash-2 Q4_K, 15 драфтов             | 21             | 21             | 23           | 9,52       |
| 2     | Mistral 5 Nano                | Mistral 5 Nano                             | Basalt v0.10.0            | MXFP4 (95B A7B); MTP 4                                            | 60             | 52             | 86           | 24,52      |
| 3     | Q4M-Host                      | Qwen4 35B-A3B · Q4M-Host                   | NInfer-all 2026-12-17.4   | UD-Q4_K_M, Q8_0 n-gram RAM; MTP 3                                 | 64             | 64             | 75           | 27,44      |
| 4     | NVFP4-Basalt                  | Qwen4 35B-A3B · NVFP4-Basalt               | Basalt v0.10.0            | NVFP4, IQ4_NL n-gram; DFlash 2 + MTP                              | 75             | 55             | 80           | 14,46      |
| 5     | Q8-BF16                       | Qwen4 35B-A3B · Q8-BF16                    | NInfer-all 2026-12-17.4   | Q8_0 (BF16 dense/MTP), BF16 n-gram SSD; MTP 3                     | 75             | 75             | 84           | 24,04      |
| 6     | Inkling 2 Mini                | Inkling 2 Mini · Basalt                    | Basalt v0.5.7 + PR        | NVFP4 (MXFP8 на последних слоях); DSpark встроен                  | 84             | 84             | 84           | 46,20      |
| 7     | IQ4-BF16-SSD                  | Qwen4 35B-A3B · IQ4-BF16 (BF16 n-gram SSD) | NInfer-all 2026-12-17.4   | UD-IQ4_XS, BF16 n-gram SSD; MTP 3                                 | 86             | 85             | 105          | 21,39      |
| 8     | Muse Glimmer 1.5 IQ3_S        | Muse Glimmer 1.5 · IQ3_S                   | llama.cpp b13604          | GSQ-RCO IQ3_S (+ vision); DFlash-2 Q4_K, 15 драфтов               | 86             | 86             | 97           | 27,08      |
| 9     | Q8-RAM                        | Qwen4 35B-A3B · Q8-RAM                     | NInfer-all 2026-12-17.4   | Q8_0, Q8_0 n-gram RAM; MTP 3                                      | 86             | 86             | 101          | 48,01      |
| 10    | IQ4-RAM                       | Qwen4 35B-A3B · IQ4-RAM                    | NInfer-all 2026-12-17.4   | UD-IQ4_XS, IQ4_NL n-gram RAM; MTP 3                               | 105            | 105            | 115          | 26,11      |
| 11    | FlashNext                     | Qwen3.8-Flash-Next                         | NInfer-all 2026-12-17.4   | GSQ-RCO Q2_0 (125B / 6B active), IQ4_NL SSD; DFlash 2 (4→7) + MTP | 164            | 165            | 166          | 43,32      |
| 12    | Inkling AtomicChat Q4_K       | Inkling 2 Mini · AtomicChat Q4_K           | llama.cpp b13604 + DSpark | AD-Q4_K (эксперты в RAM); DSpark Q8_0, 3 драфта                   | 171            | 173            | 182          | 101,23     |
| 13    | Inkling GSQ IQ3_XS            | Inkling 2 Mini · GSQ-RCO IQ3_XS            | llama.cpp b13604 + DSpark | IQ3_XS (3,55 bpw), all-GPU; DSpark Q8_0, 3 драфта                 | 186            | 190            | 186          | 70,66      |
| 14    | Inkling drofn 16GB 128K       | Inkling 2 Mini · drofn 16GB 128K           | llama.cpp b13604          | NVFP4/IQ mixed 16GB recipe, all-GPU; без драфтера                 | 200            | 203            | 204          | 82,20      |
| 15    | Inkling GSQ IQ4_XS (q4, 128K) | Inkling 2 Mini · GSQ-RCO IQ4_XS (q4, 128K) | llama.cpp b13604 + DSpark | IQ4_XS (4,15 bpw), all-GPU, q4 KV; DSpark Q8_0, 3 драфта          | 363            | 373            | 367          | 152,72     |

**DeepSeek Flash (low) для сравнения**

| Модель               | Полное название                                  | Движок                           | Квантование и ускорение                        | Шагов в сессии | Вызовов модели | Инструментов | Время, мин |
| -------------------- | ------------------------------------------------ | -------------------------------- | ---------------------------------------------- | -------------- | -------------- | ------------ | ---------- |
| DeepSeek Flash (low) | DeepSeek Flash (V4.1-Flash-1214) · low reasoning | DeepSeek API (deepseek-official) | V4.1-Flash-1214 (удалённый API); reasoning low | 131            | 131            | 137          | 24,02      |

Полные названия, движки и параметры запуска — в [full-results.md](full-results.md).
