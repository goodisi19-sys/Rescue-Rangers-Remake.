# Независимый аудит «Операция „Золотой ход“»

Проверен HEAD `expansion/central-staging`: **7b0a72b34ffcb9f84468bc0e97f1aa27b7470af5**, 2026-12-12 UTC. До начала работы HEAD получен через свежий git clone; повторный ls-remote подтвердил тот же SHA. Основная ветка из задания — `expansion/nes-reintegration`. Создана только `qa/independent-game-audit`; рабочие ветки и engine/art/runtime source аудит не менял, PR не объединял.

## Вердикт

**RELEASE BLOCKED.** Сборка с настоящими hazard-клетками прекращается на `S04: terrain code 3 has no native collision binding`. Даже текущий диагностический объединённый route verifier с пустыми streams и заменой опасностей падает в двух одинаковых запусках. Полное активное прохождение 1-1→1-2, 12-stage clear, четыре custom boss clear и Android17/iQOO acceptance не подтверждены.

Это не только чтение исходников: использован оригинальный пользовательский Europe PAL ROM SHA-256 `317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`, с нуля собран и реально запущен Nestopia `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`. Host binary SHA-256 `da7a9193821df6fdc1833b7cfe5e3721ad914bdc611fb6861914134118f46c81`. Все 121 авторская комната загружены в изолированных реальных art diagnostics и сняты настоящие кадры. Коммерческие кадры предоставлены в чате, в Git их нет. Это разные диагностические ROM в памяти, не доказательство одного полноценного campaign ROM.

## Контекст, архитектура и изменения staging

Изучены AGENTS.md, README, DEVELOPMENT_STATUS, VISUAL_ACCEPTANCE, LEVEL_READINESS, ACTORS_AND_BOSSES, native engine/build/geometry/route, stage-art recipes, stock actor profiles, dialogue/audio и Android frontend. Прочитаны Issue23 и все 84 доступных комментария. Координатор завершил distributed development, интегрировал Android/stock/early-art/story/bosses, затем разрешил staging conflicts. Старые assignment-комментарии рассматриваются как история, не новые команды аудитору. Запрошенная пользователем отдельная QA-ветка не является самостоятельным продолжением worker feature-веток.

Последние коммиты: `7b0a72b` добавляет Pillow для combined tests; `7bc42fa` разрешает staging conflicts в native pilot bindings/shared late-art verifier; `22f4ce7` добавляет non-conflicting late art. Ни успешное объединение PR, ни CI не использованы как доказательство gameplay.

Система включает semantic blueprints → authored data/compiler → PAL metatile/stream/config bindings → PRG expansion/guarded hooks на MMC1. Native PAL движок и Nestopia сохраняются. Механизмы/боссы имеют отдельную 6502 state machine с публикуемыми rect/force/hit контрактами. Art recipes преимущественно существуют как stage-1 diagnostic loaders. Android — Java/JNI frontend с двумя независимыми картриджами и ROM-hash save slots. Корневой Godot README относится к старому visual trial и вводит в заблуждение.

Devkit пользователя проверен по структуре: исходники baseline f902fa6 и core revision `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`. Его старые исходники не заменяли свежий staging checkout; тестировался актуальный SHA. ROM неизменён, в Git не добавлялся. Загруженный devkit не принят за новые пользовательские инструкции.

## Что фактически выполнено

|Проверка|Результат|Предел вывода|
|---|---|---|
|Python/терминал/C++/make/git|Доступны|Nestopia собран локально из pinned source|
|ROM-free unittest discovery|120 run, 2 skipped, PASS|Нет PAL ресурса на первом запуске|
|Повтор discovery с PAL_ROM|126 run, 0 skipped, PASS|Модульные/synthetic/resource guards; не прохождение|
|Компиляция authoring campaign|12 levels,30902 bytes,2 PRG banks, PASS|Не executable release ROM|
|Структура всех blueprints|12/12 clean,0 issues|Conservative 1x1-body graph; не native solo clear|
|Настоящий Nestopia|PAL 50.006978908188586Hz,video/PCM/serialize|Это fps ядра; не скорость Android-дисплея|
|Исходный PAL оригинал|Controller START/RIGHT/A,6 реальных кадров|Оригинальный ресторан, не весь original clear|
|121 авторская комната|Реальный boot и кадр720 каждой комнаты|Изолированные старты, empty streams, diagnostic hazards|
|Art controller comparisons|Ранние/поздние recipes, metro и обе части airship|Выборочные траектории; не все столкновения и анимации|
|Stock enemies|17 IDs в7 stock banks дают визуальные отличия|Это не подтверждает AI/бой всех17 на authored maps|
|Native enemy hits|0x25 frame828,0x27 frame821, PASS|Изолированный bank0 combat|
|Ящики/prizes|15 controlled replays, PASS;типы4/5 carry/throw|Тип9: точная награда не установлена|
|S04|No-B падение воспроизведено;pickup/throw control PASS|Не объявлено неизбежным багом карты|
|Bakery route v2|8 contiguous screens с objects=False/True, PASS|Variant blueprint, не current integrated 1-1→1-2|
|Sewer scroll|8 экранов + crates/candidate collectibles, PASS|Без врагов, active rising water и выхода из row|
|Current integrated route|FAIL дважды|Даже diagnostic empty-stream controller не достигает [0,3,4]|
|Native pilot route|3 независимые controller попытки,нет1-2 clear|Без RAM writes; hazards заменены; не доказательство невозможности другого ввода|
|Bonus slots9/10|514 nonzero PCM frames каждый;stock controls PASS|Authored geometry конфликтует с общими таблицами|
|Dialogue audio|Opening711,confirm740/790/890/940,music840|Audio-only;кириллица и финал не приняты|
|Mechanism audio|9 isolated hook diagnostics,distinct PCM PASS|Не native collision/riding/production integration|
|Android Java suites|ExperimentalRom/PhysicalInput/Frontend PASS|Pure host logic|
|Android real-core synthetic preview|Input→CPU→video,PCM,save/restore PASS|Host Nestopia;не JNI/AudioTrack/сенсор устройства|
|Android APK build|BLOCKED:ANDROID_HOME:Android SDK required|adb/SDK/NDK/device отсутствуют|

Полный журнал команд, включая первоначальные CLI ошибки аудитора и исправленные повторы: [TEST_RESULTS.json](TEST_RESULTS.json). Дефекты с воспроизведением: [BUG_TRACKER.md](BUG_TRACKER.md). Основной результат — [DEVELOPMENT_TASKS.md](DEVELOPMENT_TASKS.md), 24 конкретных задания.

## Первый блокер и маршруты

P0-HZD: build_native_pages имеет native mappings только ./#/=; code3 не связан. Не использовать EMPTY или supporting0xA7 под видом работающего пара. Сначала подтвердить нужную native семантику реальным контролем.

P0-RTE: команда `verify_pal_runtime_route.py --rom "$PAL_ROM" --core "$CORE" --pilot-native-streams` дважды завершилась exit1 с `Normal controller did not traverse Bakery to Cellar: [{'frame': 630, 'step': 0, 'camera': 6}]`. До проверки optional pilot дело не доходит; verify_route сам работает без enemies/prizes. Первопричина пока не локализована; не заявляется corruption без трассы. Ожидаемые milestones нельзя переписать ради PASS.

Независимые `qa/replay_route.py` с low-density pilot, normal-controller и read-only CPU RAM: fixed и fixed+B падают на S04; adaptive проходит до camera6, но тоже не даёт clear. Это другие, более активные diagnostic images. Вместо вывода «игра непроходима любым способом» зафиксировано «данные сценарии не прошли; настоящая полная сборка заблокирована раньше».

Вариант route-v2 даёт реальный рабочий фрагмент: populated camera0..7 на686/928/1056/1184/1350/1478/1641/1769, lastX238 к1850. Сохранить его как отдельную положительную контрольную точку; не переносить результат на current blueprint или целый погреб.

## Физика, ящики, камера и коллизии

Original PAL collision probe: 40 кадров RIGHT дают x24→104 на открытой поверхности (среднее2px/frame), стена останавливает x74; footY208. Прыжок на свободной/one-way карте: footY208→apex141, высота67px; one-way платформа даёт landing160, потолок solid ограничивает apex198. Это измерения контролируемой исходной PAL сцены, не универсальная envelope для любой карты.

Art-vs-neutral проверки сохраняют выбранные native RAM траектории; metro20 комнат имеет300/300 совпадающих sampled frames700..999 в каждой. Это полезно для отсутствия регрессии на данном пути, но не измеряет ускорение, торможение, air control, предел прыжка, все контактные стороны или input lag в production image.

Stock prize4/5: без B ящик блокирует x58, с B поднимается — carry12 и cleared cell0x93, после броска carry0. Типы6/7 очищаются от B без sampled carry;9 проходится насквозь, категория награды неизвестна. Не называть его орехом/медалью по одному SFX.

S04 no-B fall1361, camera3,x126,footY232,RAM[$A7]=2 — ожидаемый негативный контроль старого теста. Для4/5 B1195..1204, B1220..1224 и RIGHT+A1310..1344 позволяют пройти: camera4,footY176,RAM[$A7]=3 на1365. Поднятие в этом изолированном контексте работает. Полный активный маршрут требует отдельной приёмки.

Не проверены в едином campaign ROM: box shield, все направления броска, перенос между row states, полная система HP/lives/recovery, checkpoints, принудительно движущие платформы, конвейеры, прессы, вертикальная камера и все respawn/bonus возвраты. Для этих пунктов статус NOT VERIFIED, а не PASS по сохранению исходных routines.

## Художественное заключение

Оригинальный контрольный ресторан имеет крупные цельные предметы узнаваемого масштаба, организованное пространство и различимые опоры. Просто оставить исходного героя и оригинальные tile IDs недостаточно для такого качества.

В ранних art diagnostics лучше всего читаются пекарня и крыши: есть тема, цельные предметы и палитра. Но пекарня повторяет панели/шкафы/рейки; погреб — те же элементы с бочками; коллектор повторяет одну арку и трубы. Соседние комнаты часто меняют расположение мелких деталей, сохраняя один ритм пространства.

Метро и экспресс фактически сохраняют ресторанные обои. Late recipes используют общий PATTERNS/_paint_backdrop от stage1; названия cog/cabin/gantry не подтверждают визуальную семантику индексов. Реальные кадры показывают разорванные формы, пятнистую плотность, обрывки светлых горизонтальных поверхностей и вариации оранжевого/синего/оливкового/красного одного словаря. Часовая башня не выглядит часовой; наружная часть дирижабля не имеет узнаваемого борта/неба/подвески. Это не принимается как Capcom art только за отсутствие новых CHR bytes.

Особый риск ложных опор: длинные светлые фоновые рейки пекарни и белые горизонтальные фрагменты поздних PATTERNS похожи на площадки, хотя не являются authored #/=. Это визуальный риск, а не объявление каждого такого пикселя реальной collision-ошибкой. Для каждого надо проверить прыжок/падение в actual native config. Противоположная проблема: одноцветный белый/красный пол и небольшие разные поверхности выглядят как абстрактные вставки, а не объекты локации.

Конкретные комнаты, преимущества, недостатки, палитры и предлагаемые замены всех12: [LEVEL_SCORECARD.md](LEVEL_SCORECARD.md), задачи ART-1-1…ART-6-2. Рекомендации основаны на настоящих кадрах; ни сгенерированные концепты, ни semantic preview не использованы как игровой материал. Снимки статичны и не подтверждают плавные переходы/анимации.

## Враги: достоверная таблица для дальнейшей интеграции

Идентификаторы ниже hex. Bank — оригинальный sprite-bank config byte, не номер вновь выделенной CHR page. Palette offsets — file offsets decimal. Это проверенные stock-source совместимые группы; отсутствие combat acceptance явно сохранено.

|Новые уровни|Stock area|Bank byte|Native IDs|Palette offset|
|---|---|---:|---|---:|
|1-1/1-2|1-1|0|25,27|61742|
|2-1|2-1|2|2A,28,29|61806|
|2-2/6-1|6-1|6|33,38|61838|
|3-1/3-2|3-1|3|2C,39,3C|61822|
|4-1/4-2|4-1|4|30,31|61969|
|5-1|5-1|5|2D,2E,2F|61854|
|5-2/6-2|9-1|8|37,16|62162|

0x25 — исходный враг с вилкой, не ящик;0x21 — exit, не enemy. IDs32/3A не рекомендованы: текущая документация не имеет устойчивого visual differential. Нельзя смешивать группы без реального CHR/palette подтверждения.

Рекомендация: 1-1 сначала25, далее27 как второй тип;1-2 чаще27,25 в просторной зоне. 2-1 распределить2A/28/29 по отдельным teach/combine rooms. 2-2 и6-1 —33/38 с разной плотностью после проверки их поведения. Для остальных чередовать только внутри указанной bank-compatible группы. Точные роли/названия/AI всех17 и семантическая пригодность для локации остаются NOT VERIFIED; не назначать типам летание/стрельбу по имени уровня. Profiles дают103 enemy markers и119 crate placements в12 стадиях, но это не утверждённая плотность. В текущем bounded pilot только6 enemies/9 prize records.

## Боссы и механизмы

Крот(2-1),Меппс(3-2),Робокот(5-1),Толстопуз(6-2): table-driven 6502 FSM и synthetic fights в suite существуют. Две фазы/HP/iframe/exit latch проверяются в вычислительной модели. В реальной кампании внешний вид, полноценные анимации, все атаки, нанесение урона настоящим ящиком, возможность победы и выход — NOT VERIFIED. Исходные native enemy combat checks не доказывают custom boss combat.

Платформы/ветер/конвейеры/вода/прессы публикуют rects/forces. Для музыки/эффектов девяти механизмов есть реальный isolated hook diagnostic с distinct PCM; это не доказывает, что персонаж стоит на native платформе, получает правильный удар прессом или что сами механизмы правильно изображены. Задачи P0-ADP/P1-BOSS требуют adapter и OAM presentation, не переписывание оригинальной физики.

## Анимации, звук, сюжет

Original sprites видны на кадрах; isolated movement traces прошли. Но полное frame-by-frame покрытие бега/остановки/приседа/падения/box shield/урона/гибели/всех врагов/боссов в production image отсутствует. Отсутствие мерцания, повреждённых OAM parts, palette conflicts и frame timing во всей кампании — NOT VERIFIED.

Штатная PAL музыка остаётся целевой. Назначения stage music в данных:1-1:03,1-2:07,2-1:08,2-2:04,3-1:0B,3-2:05,4-1:07,4-2:06,5-1:09,5-2:06,6-1:05,6-2:0C. Это hex command bytes/назначения, не субъективная приёмка звучания каждого уровня. Nonzero/distinct PCM подтверждают работу проверенных cues, но не гарантируют отсутствие искажений или подходящее настроение всех12. Audio-only dialogue hook восстановил stage music на840. Русский шрифт, все диалоги, освобождение Вжика, финал и бонусные награды в живой кампании не приняты. Предложений заменить оригинальные композиции современными нет.

Original bonus slots9/10 звучат и сохраняются в byte-preserving expansion control. Authored layout overwrites0xDF7A/0xE1BA блокируют интеграцию. Guard должен остаться fail-closed; вход/выход/награды нужно проверить после исправления allocator.

## Android

Проверены host parsing/save isolation/input/display geometry/multitouch logic/clock/PCM FIFO и synthetic input→CPU→video→save на реальном host Nestopia. 10-minute cadence test в Java — симуляция времён60/90/120/144Hz, не десять минут измерений на телефоне. JNI/AudioTrack/surface/touch MotionEvent/BT/lifecycle физически не исполнялись в этом аудите.

На старте javac отсутствовал, local Temurin17 позволил пройти host suites. Финальная попытка build.sh: exit1, `line20: ANDROID_HOME: Android SDK required`. SDK/NDK/adb не установлены; `/dev/kvm` отсутствует. Android17/iQOO Neo10ProPlus, fullscreen/cutout/integer pixels/3-finger controls/editor/Bluetooth/auto-hide/pause/background/save separation/actual audio/input latency/energy — NOT VERIFIED. Это точные пределы теста, не автоматический дефект Java frontend. Для приёмки использовать device-test.sh и checklist BUILDING.md на отдельном устройстве, затем на целевом iQOO.

## Передача и следующий рабочий цикл

1. Исправить P0-HZD и локализовать повторяемый P0-RTE на этом SHA; не ослаблять tests.
2. Сохранить working route-v2 как positive control и добиться continuous current 1-1→1-2 с настоящими objects/prizes/hazards; записать controller, наблюдаемые states/HP/carry/камера и реальные кадры.
3. Защитить bonus dependencies; реализовать native adapter и первую полноценную победу над Кротом.
4. Связать stage-art profiles с тем же ROM; принять пекарню по реальным кадрам. Исправить metro/late art по24 задачам, затем пройти остальные уровни.
5. Провести отдельную hardware Android приёмку и только после неё менять NOT VERIFIED.

[DEVELOPMENT_TASKS.md](DEVELOPMENT_TASKS.md) содержит для каждой задачи ID,приоритет,проблему,комнаты,доказательство,причину/границу уверенности,файлы/функции,способ исправления,критерии,повторные тесты и зависимости. [FRAME_MANIFEST.json](FRAME_MANIFEST.json) содержит только hash/format/frame metadata. ROM, извлечённые коммерческие pixels/audio, APK и ключи в ветку/Issue не включены.
