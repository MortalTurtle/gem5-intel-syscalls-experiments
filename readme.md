# gem5 X86O3CPU Full-System эксперименты сравнения механизмов системных вызовов: INT 0x80 / SYSENTER / SYSCALL

## Структура проекта:
    conf/x86_o3_fs.py           — скрипт FS-конфигурации (O3 CPU)
    scripts/obtain_resources.py — загрузка ядра и образа диска
    src/test_int.c              — тест INT 0x80   (32-бит)
    src/test_sysenter.c         — тест SYSENTER   (32-бит)
    src/test_syscall.c          — тест SYSCALL    (64-бит)
    results/                    — статистика прогонов

## Быстрый старт:
    'make build'          # собрать тестовые программы
    'make resources'      # скачать ядро и образ диска
    'make run-all'        # прогнать все три механизма + сводная таблица
