# Музыка и звук «Операции „Золотой ход“»

Обе кампании используют штатную музыку, звуковые эффекты и звуковой движок Europe PAL. Классический картридж сохраняется побайтно. Назначения двенадцати уровней хранятся в [профиле штатных команд](../audio/pal_stock_profile.json), который связывает авторские назначения со сценами оригинала.

Для сегментов одного уровня используется одна команда из байта 19 конфигурации. Бонусные комнаты получают проверенную штатную команду. При активации босса и первой атаке звуковой драйвер получает соответствующие штатные команды из [таблицы событий боссов](../audio/BOSS_EVENTS.md).

Адрес диспетчера, регистр команды и результаты PAL-прогонов задокументированы в [техническом описании](../audio/NATIVE_EVENTS.md). В ветке аудиорегрессии добавлены привязки штатных команд к вступлению (0F), спасению Вжика (17) и финалу (18). Обычные диалоги сохраняют текущую тему; вступление восстанавливает прежнюю ненулевую команду после закрытия сцены. Эти назначения опираются на наблюдения оригинального PAL-драйвера, но являются новыми авторскими привязками. Реальное звучание в новых сценах, продолжение финала (19/1A), приоритеты эффектов и темп ещё не подтверждены.

Для приёмки нужны прогоны входа и выхода каждого уровня, бонусных комнат, четырёх боссов и финала. Проверяются смена и зацикливание тем, звуковые эффекты, смерть и повторный вход, пауза, PAL-частота и звук Android.

## Проверки аудиорегрессии

- `python tools/dialogue_story.py self-test`: локально PASS; SHA-1 blob 2e7f6aaff280d3a26fbba8dd831222f060e6a2b3.
- `python tools/test_dialogue.py`: добавлена проверка одноразовых вызовов драйвера, восстановления музыки после вступления и условий спасения/финала. Исполнение полной 6502-проверки пока не подтверждено.
- `python tools/test_pal_jump_audio.py --self-test`: проверка логики сравнения, 6 синтетических тестов. Реальный прыжок проверяется только на локальном PAL ROM и Nestopia.
- GitHub Actions run 48835282271 завершился failure; все четыре задания вернули пустые/недоступные сведения о шагах. Нет подтверждённой успешной сборки этой ветки. Не объединять с основной веткой до воспроизводимой сборки и реального PAL-прогона.

## Mechanisms, native bonuses and dialogue confirmation

Verified on the exact Europe ROM with the pinned Nestopia core: a type-9 native collectible at the fixture cell disappears on normal controller contact and issues $22 at frame 768. No-contact and crate controls do not issue $22; the stage music latch remains $03. Native menu confirmation issues $32 at frame 360 versus a no-confirmation control, with the music latch $01 unchanged. Both controls have distinct nonzero PCM. See tools/verify_pal_bonus_ui_audio.py.

The expansion uses original action cues as authored analogues: steam, water contact and wind $24; platform reversals, conveyor contact, electric activation and crane reversals $32; press activation and gear reversals $2D. These are **not** claims of dedicated stock mechanism sound recordings. They are edge-triggered and share a 12-frame cooldown. Player damage and accepted boss damage have precedence; the original SFX dispatcher governs pending native music priority. Dialogue A/START edges use the native $32 confirmation, without issuing a new music command.

Synthetic mechanism tests cover all nine classes and cooldown; dialogue tests cover held-button debounce and unchanged music latch. The original source ROM and PCM are never uploaded. The full stock-loader diagnostic (pal_campaign_geometry_image.py) still has dormant custom actor/dialogue hooks and empty prize streams: do not certify a complete campaign audio replay from CI or stock fixtures alone.

### Real-core mechanism audio replay

The active actor tick hook was exercised in a private PAL diagnostic with authored campaign geometry and isolated mechanism fixtures. Nine of nine mechanism types issued their expected SFX with stable stage music latch $03; the no-actor control issued none of those commands. The tests exposed and corrected an inclusive conveyor/crane foot-boundary bug and water warning priority (the warning is now one tile before contact). Water issued $24 at frame 722, then damage $25 at 754; conveyor issued $32 at 711. No proprietary ROM/PCM was exported. These are isolated runtime fixtures, not a complete playthrough or a visual/collision certification. See tools/verify_pal_expansion_mechanism_audio.py.

### Audio regression results (exact PAL ROM, pinned Nestopia)

- All 46 native config slots tested independently: expected spawn and music command observed at frame 692; nonzero PCM in all 158 remaining frames of each 850-frame replay. This checks slot entry, not continuous transitions.
- Active expansion dialogue hook: boot scene requested $0F at frame 711; confirmations $32 at frames 740 and 790; restored stage music $03 at frame 840. Subsequent stage-entry dialogue confirmations at 890 and 940. No-confirmation control held the story theme, and no-dialogue control did not issue those cues. The font was deliberately not installed in this audio-only diagnostic; visual correctness, final story playback and actual campaign-wide integration remain unverified.
- All nine real PAL mechanism fixtures, seven actor tests and seven dialogue tests passed with the exact engine blob `f91aaadcf115359ecb2c3f70aea5fc83cade426c`. Original menu, bonus, enemy impact, pickup, throw, jump and original room music checks also passed. Music differential: 562 differing PCM frames, 17 identical video checkpoints, no cumulative sample drift.
