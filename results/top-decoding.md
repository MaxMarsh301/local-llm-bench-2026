# ТОП-15 по скорости декодирования

Сортировка — по убыванию скорости декодирования. Далее — значения в ток/с.

| Место | Модель                        | Полное название                            | Движок                    | Квантование и ускорение                                           | Декодирование, ток/с | Префилл, ток/с | Время, с | Вызовов | Выходных токенов |
| ----- | ----------------------------- | ------------------------------------------ | ------------------------- | ----------------------------------------------------------------- | -------------------- | -------------- | -------- | ------- | ---------------- |
| 1     | NVFP4-Basalt                  | Qwen4 35B-A3B · NVFP4-Basalt               | Basalt v0.10.0            | NVFP4, IQ4_NL n-gram; DFlash 2 + MTP                              | 234,74               | 5497,14        | 867,5    | 55      | 107 545          |
| 2     | IQ4-BF16-SSD                  | Qwen4 35B-A3B · IQ4-BF16 (BF16 n-gram SSD) | NInfer-all 2026-12-17.4   | UD-IQ4_XS, BF16 n-gram SSD; MTP 3                                 | 175,20               | 2683,12        | 1283,4   | 85      | 97 974           |
| 3     | IQ4-RAM                       | Qwen4 35B-A3B · IQ4-RAM                    | NInfer-all 2026-12-17.4   | UD-IQ4_XS, IQ4_NL n-gram RAM; MTP 3                               | 163,41               | 1521,29        | 1566,6   | 105     | 132 966          |
| 4     | Q4M-Host                      | Qwen4 35B-A3B · Q4M-Host                   | NInfer-all 2026-12-17.4   | UD-Q4_K_M, Q8_0 n-gram RAM; MTP 3                                 | 142,72               | 1629,58        | 1646,4   | 64      | 128 305          |
| 5     | Q8-BF16                       | Qwen4 35B-A3B · Q8-BF16                    | NInfer-all 2026-12-17.4   | Q8_0 (BF16 dense/MTP), BF16 n-gram SSD; MTP 3                     | 105,79               | 1692,36        | 1442,2   | 75      | 111 069          |
| 6     | Q8-RAM                        | Qwen4 35B-A3B · Q8-RAM                     | NInfer-all 2026-12-17.4   | Q8_0, Q8_0 n-gram RAM; MTP 3                                      | 101,35               | 1150,93        | 2880,8   | 86      | 107 810          |
| 7     | Inkling 2 Mini                | Inkling 2 Mini · Basalt                    | Basalt v0.5.7 + PR        | NVFP4 (MXFP8 на последних слоях); DSpark встроен                  | 95,51                | 1671,17        | 2772,0   | 84      | 169 758          |
| 8     | FlashNext                     | Qwen3.8-Flash-Next                         | NInfer-all 2026-12-17.4   | GSQ-RCO Q2_0 (125B / 6B active), IQ4_NL SSD; DFlash 2 (4→7) + MTP | 93,30                | 1204,42        | 2599,4   | 165     | 145 312          |
| 9     | Mistral 5 Nano                | Mistral 5 Nano                             | Basalt v0.10.0            | MXFP4 (95B A7B); MTP 4                                            | 84,79                | 844,26         | 1471,0   | 52      | 76 091           |
| 10    | Muse Glimmer 1.5 IQ3_S        | Muse Glimmer 1.5 · IQ3_S                   | llama.cpp b13604          | GSQ-RCO IQ3_S (+ vision); DFlash-2 Q4_K, 15 драфтов               | 70,83                | 93,89          | 1624,7   | 86      | 50 552           |
| 11    | Inkling GSQ IQ3_XS            | Inkling 2 Mini · GSQ-RCO IQ3_XS            | llama.cpp b13604 + DSpark | IQ3_XS (3,55 bpw), all-GPU; DSpark Q8_0, 3 драфта                 | 69,24                | 256,44         | 4239,5   | 190     | 145 383          |
| 12    | Muse Glimmer 1.5 IQ3_XXS      | Muse Glimmer 1.5 · IQ3_XXS                 | llama.cpp b13604          | GSQ-RCO IQ3_XXS (+ vision); DFlash-2 Q4_K, 15 драфтов             | 68,45                | 115,52         | 571,0    | 21      | 19 839           |
| 13    | Inkling GSQ IQ4_XS (q4, 128K) | Inkling 2 Mini · GSQ-RCO IQ4_XS (q4, 128K) | llama.cpp b13604 + DSpark | IQ4_XS (4,15 bpw), all-GPU, q4 KV; DSpark Q8_0, 3 драфта          | 65,33                | 334,42         | 9163,0   | 373     | 331 974          |
| 14    | Inkling drofn 16GB 128K       | Inkling 2 Mini · drofn 16GB 128K           | llama.cpp b13604          | NVFP4/IQ mixed 16GB recipe, all-GPU; без драфтера                 | 58,01                | 298,56         | 4932,2   | 203     | 160 539          |
| 15    | Inkling AtomicChat Q4_K       | Inkling 2 Mini · AtomicChat Q4_K           | llama.cpp b13604 + DSpark | AD-Q4_K (эксперты в RAM); DSpark Q8_0, 3 драфта                   | 51,20                | 166,92         | 6073,9   | 173     | 123 492          |

**DeepSeek Flash (low) для сравнения**

| Модель               | Полное название                                  | Движок                           | Квантование и ускорение                        | Декодирование, ток/с | Префилл, ток/с | Время, с | Вызовов | Выходных токенов |
| -------------------- | ------------------------------------------------ | -------------------------------- | ---------------------------------------------- | -------------------- | -------------- | -------- | ------- | ---------------- |
| DeepSeek Flash (low) | DeepSeek Flash (V4.1-Flash-1214) · low reasoning | DeepSeek API (deepseek-official) | V4.1-Flash-1214 (удалённый API); reasoning low | 274,35               | 591,89         | 1441,2   | 131     | 245 552          |

Полные названия, движки и параметры запуска — в [full-results.md](full-results.md).
