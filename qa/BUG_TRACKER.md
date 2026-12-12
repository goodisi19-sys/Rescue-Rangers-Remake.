# Дефекты и результаты воспроизведения

Проверен `7b0a72b34ffcb9f84468bc0e97f1aa27b7470af5`; ядро `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`; ROM SHA-256 `317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`. Original ROM immutable. Frame0 = первый retro_run; изображения в qa отсутствуют.

|ID|Тип доказательства|Статус|
|---|---|---|
|P0-HZD|Фактический build fail|OPEN, подтверждён дважды|
|P0-RTE|Фактический real-core verifier fail|OPEN, два идентичных запуска|
|P0-BON|Достоверная перезапись stock dependency spans|OPEN; guard правильно отклоняет образ|
|P0-ADP|Статическая незавершённость и отсутствие native acceptance|BLOCKED INTEGRATION; corruption не заявляется|
|P1-ARTLINK|Статика pipeline + реальные разные кадры|OPEN|
|ART-3-1..ART-6-2|Реальный визуальный дефект композиции/тематики|OPEN|
|P1-CAP|Воспроизводимый ROM-free pixel decoder defect|OPEN в основном helper; независимый QA writer корректен|
|P1-ENM/P1-BOSS/P1-STORY|Ограничение интеграции, НЕ доказанный баг каждой функции|NOT VERIFIED в production|
|P3-ANDROID|Ограничение среды/приёмки|NOT VERIFIED; host tests PASS|

## Минимальное воспроизведение P0-HZD

```sh
python3 tools/pal_campaign_geometry_image.py "$PAL_ROM" design/blueprints/*.json --pilot-native-streams
```

Ожидание: полноценный playable образ с hazard binding. Факт: exit1, `S04: terrain code 3 has no native collision binding`. Эмулятор не запущен, frame N/A. Не применять `--diagnostic-pits` как исправление.

## Минимальное воспроизведение P0-RTE

```sh
python3 tools/verify_pal_runtime_route.py --rom "$PAL_ROM" --core "$CORE" --pilot-native-streams
```

Оба запуска: exit1, `Normal controller did not traverse Bakery to Cellar: [{'frame': 630, 'step': 0, 'camera': 6}]`. Ожидание steps [0,3,4]. Ошибка происходит в verify_route до вызова verify_streams; основной маршрут использует пустые objects/prizes и diagnostic pits. Это реальная регрессия самого acceptance replay; точная первопричина пока не установлена.

## S04: прежнее падение и поднятие ящика

`verify_pal_stock_s04.py` PASS означает воспроизведение **ожидаемого данным тестом падения**, а не готовность маршрута. На нейтральном восьмиэкранном префиксе без hazards, с ящиком S04, controller без B: frame1361, state4, camera3, x126, footY232, RAM[$A7]=2. empty и actors controls доходят до camera7 и не падают на S04.

`verify_pal_stock_s04_pickup.py` PASS для типов4/5: B в [1195,1205) и [1220,1225), корректирующий RIGHT+A в [1310,1345); carry12 на1195/1215, carry0 на1220; camera4 и footY176/RAM[$A7]=3 на1365. Значит, поднятие/бросок работают в этой изолированной карте; падение сценария без B не доказывает неизбежный урон или ошибку collision. В production route эта механика ещё не принята.

## Независимые попытки low-density pilot, без RAM writes

`qa/replay_route.py --diagnostic-pits`: 3000 кадров, обе существующие карты/stream pilot, обычный controller. Fixed input: вход S04 camera3 frame1614, падение/уменьшение RAM[$A7] frame1657 footY227, возврат camera0 frame1781; 1-2 не достигнут. Добавление периодического B не дало clear. Адаптивный RIGHT/A/B по read-only state достиг camera6 frame2380, RAM[$A7] уменьшилась на frame2371 и вернулся camera0 frame2581. Это **не доказательство невозможности другого ввода** и не замена P0-HZD/P0-RTE.

## Контроль working variant

`verify_bakery_route_v2.py --rom "$PAL_ROM" --core "$CORE"`: PASS в обоих вариантах objects=False/True. В populated variant входы camera0..7:686,928,1056,1184,1350,1478,1641,1769; lastX238 к1850 кадрам. Это другой blueprint `design/variants/bakery-route-v2.json`, первые 8 экранов, не полный current 1-1→1-2 и не active steam acceptance. Сохранить этот проверенный фрагмент как baseline.

## Ошибки запуска аудитора

В первом batch три verifier были вызваны с неправильной формой CLI: bank0_combat и sewer_scroll получили positional вместо --rom/--core, airship не получил --blueprint. Exit2 были ошибками команды аудитора, не дефектами проекта. Все три повторены с правильными аргументами и прошли. Сырые результаты не подменены; в JSON initial/retry хранятся отдельно.

До получения ROM был javac: command not found. Установка user-local Temurin17 позволила пройти host suites. apt download openjdk-21-jdk-headless: Unable to locate package — обход через user-local JDK, без изменения sandbox. APK build остался заблокирован: `ANDROID_HOME: Android SDK required`.

Полные причины, файлы и 10-пунктные критерии исправлений: [DEVELOPMENT_TASKS.md](DEVELOPMENT_TASKS.md).
