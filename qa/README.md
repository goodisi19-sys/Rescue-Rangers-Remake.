# Воспроизведение независимого аудита

Проверяемая база: `7b0a72b34ffcb9f84468bc0e97f1aa27b7470af5` из `expansion/central-staging`.
Нужны Python3.12+, Pillow, C++/make для ядра и JDK17+ для host Android tests.

```sh
git clone https://github.com/libretro/nestopia /private/work/nestopia
git -C /private/work/nestopia checkout 42058b8d0dd3f1cad84dce3ada9cc42724b57e69
make -C /private/work/nestopia/libretro platform=unix -j2
# PAL_ROM — путь к лично предоставленному Europe PAL; CORE — host .so.
python3 qa/run_checks.py --rom "$PAL_ROM" --core "$CORE" --private-dir /private/qa-logs
bash android-nes/test.sh /private/synthetic.nes
python3 android-nes/preview_core_check.py "$CORE" /private/synthetic.nes
python3 qa/capture_frames.py "$PAL_ROM" "$CORE" /private/frames --stage original
python3 qa/capture_frames.py "$PAL_ROM" "$CORE" /private/frames --stage 1-1
# Повторить --stage для остальных 11 уровней. Это isolated art diagnostics.
python3 qa/replay_route.py "$PAL_ROM" "$CORE" --diagnostic-pits --frames-dir /private/pilot-frames
python3 qa/replay_route.py "$PAL_ROM" "$CORE" --diagnostic-pits --adaptive
python3 qa/probe_capture_format.py
```

Скрипты не получают ROM из интернета, не изменяют source ROM и не пишут RAM для прохождения. Папки /private — примеры: используйте доступные собственные пути **вне checkout**, не подменяйте системный HOME. Нельзя добавлять private logs/frames/ROM в Git.

`run_checks.py` сохраняет stdout/stderr и exit codes и возвращает nonzero при ошибке дочерней команды. На проверяемом SHA `active-build` и `runtime-route` должны воспроизвести блокеры. Ненулевой код не следует исправлять сменой expected результата. `probe_capture_format.py` — отдельное воспроизведение дефекта, смотреть поле matches=false.

Для всех команд сохранять SHA checkout, source ROM hash и revision ядра. Схема pixel format:0=0RGB1555,1=XRGB8888,2=RGB565. capture_frames исключает повторные callbacks с тем же frame label при post-loop serialization smoke steps. В исходном helper runtime verifier это ещё не исправлено.

Сводка и статусы: AUDIT_REPORT.md, LEVEL_SCORECARD.md, BUG_TRACKER.md, DEVELOPMENT_TASKS.md, TEST_RESULTS.json. FRAME_MANIFEST.json — metadata без коммерческих кадров. Численные visual scores относятся только к изолированным реальным кадрам, не к quality score полной кампании.
