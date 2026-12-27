# ТОП-15 по количеству вызовов инструментов

Сортировка — по убыванию числа вызовов инструментов.

| Место | Модель                        | Полное название                            | Движок                    | Квантование и ускорение                                           | Вызовов инструментов | Вызовов модели | Инструментов на вызов модели |
| ----- | ----------------------------- | ------------------------------------------ | ------------------------- | ----------------------------------------------------------------- | -------------------- | -------------- | ---------------------------- |
| 1     | Inkling GSQ IQ4_XS (q4, 128K) | Inkling 2 Mini · GSQ-RCO IQ4_XS (q4, 128K) | llama.cpp b13604 + DSpark | IQ4_XS (4,15 bpw), all-GPU, q4 KV; DSpark Q8_0, 3 драфта          | 367                  | 373            | 0,98                         |
| 2     | Inkling drofn 16GB 128K       | Inkling 2 Mini · drofn 16GB 128K           | llama.cpp b13604          | NVFP4/IQ mixed 16GB recipe, all-GPU; без драфтера                 | 204                  | 203            | 1,00                         |
| 3     | Inkling GSQ IQ3_XS            | Inkling 2 Mini · GSQ-RCO IQ3_XS            | llama.cpp b13604 + DSpark | IQ3_XS (3,55 bpw), all-GPU; DSpark Q8_0, 3 драфта                 | 186                  | 190            | 0,98                         |
| 4     | Inkling AtomicChat Q4_K       | Inkling 2 Mini · AtomicChat Q4_K           | llama.cpp b13604 + DSpark | AD-Q4_K (эксперты в RAM); DSpark Q8_0, 3 драфта                   | 182                  | 173            | 1,05                         |
| 5     | FlashNext                     | Qwen3.8-Flash-Next                         | NInfer-all 2026-12-17.4   | GSQ-RCO Q2_0 (125B / 6B active), IQ4_NL SSD; DFlash 2 (4→7) + MTP | 166                  | 165            | 1,01                         |
| 6     | IQ4-RAM                       | Qwen4 35B-A3B · IQ4-RAM                    | NInfer-all 2026-12-17.4   | UD-IQ4_XS, IQ4_NL n-gram RAM; MTP 3                               | 115                  | 105            | 1,10                         |
| 7     | IQ4-BF16-SSD                  | Qwen4 35B-A3B · IQ4-BF16 (BF16 n-gram SSD) | NInfer-all 2026-12-17.4   | UD-IQ4_XS, BF16 n-gram SSD; MTP 3                                 | 105                  | 85             | 1,24                         |
| 8     | Q8-RAM                        | Qwen4 35B-A3B · Q8-RAM                     | NInfer-all 2026-12-17.4   | Q8_0, Q8_0 n-gram RAM; MTP 3                                      | 101                  | 86             | 1,17                         |
| 9     | Muse Glimmer 1.5 IQ3_S        | Muse Glimmer 1.5 · IQ3_S                   | llama.cpp b13604          | GSQ-RCO IQ3_S (+ vision); DFlash-2 Q4_K, 15 драфтов               | 97                   | 86             | 1,13                         |
| 10    | Mistral 5 Nano                | Mistral 5 Nano                             | Basalt v0.10.0            | MXFP4 (95B A7B); MTP 4                                            | 86                   | 52             | 1,65                         |
| 11    | Inkling 2 Mini                | Inkling 2 Mini · Basalt                    | Basalt v0.5.7 + PR        | NVFP4 (MXFP8 на последних слоях); DSpark встроен                  | 84                   | 84             | 1,00                         |
| 12    | Q8-BF16                       | Qwen4 35B-A3B · Q8-BF16                    | NInfer-all 2026-12-17.4   | Q8_0 (BF16 dense/MTP), BF16 n-gram SSD; MTP 3                     | 84                   | 75             | 1,12                         |
| 13    | NVFP4-Basalt                  | Qwen4 35B-A3B · NVFP4-Basalt               | Basalt v0.10.0            | NVFP4, IQ4_NL n-gram; DFlash 2 + MTP                              | 80                   | 55             | 1,45                         |
| 14    | Q4M-Host                      | Qwen4 35B-A3B · Q4M-Host                   | NInfer-all 2026-12-17.4   | UD-Q4_K_M, Q8_0 n-gram RAM; MTP 3                                 | 75                   | 64             | 1,17                         |
| 15    | Muse Glimmer 1.5 IQ3_XXS      | Muse Glimmer 1.5 · IQ3_XXS                 | llama.cpp b13604          | GSQ-RCO IQ3_XXS (+ vision); DFlash-2 Q4_K, 15 драфтов             | 23                   | 21             | 1,10                         |

**DeepSeek Flash (low) для сравнения**

| Модель               | Полное название                                  | Движок                           | Квантование и ускорение                        | Вызовов инструментов | Вызовов модели | Инструментов на вызов модели |
| -------------------- | ------------------------------------------------ | -------------------------------- | ---------------------------------------------- | -------------------- | -------------- | ---------------------------- |
| DeepSeek Flash (low) | DeepSeek Flash (V4.1-Flash-1214) · low reasoning | DeepSeek API (deepseek-official) | V4.1-Flash-1214 (удалённый API); reasoning low | 137                  | 131            | 1,05                         |

Полные названия, движки и параметры запуска — в [full-results.md](full-results.md).
