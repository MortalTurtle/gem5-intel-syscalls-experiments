SHELL      := /bin/bash
CC         := gcc
CFLAGS     ?= -O2 -static -fno-pie -no-pie
PYTHON     ?= python3

ROOT       := $(CURDIR)
CONF_DIR   := $(ROOT)/conf
CONF       := $(CONF_DIR)/x86_o3_fs.py
RESULTS    := $(ROOT)/results
RESOURCES  := $(ROOT)/resources
BUILD      := $(ROOT)/build
KERNEL     := $(RESOURCES)/vmlinux
DISK_IMG   := $(RESOURCES)/x86-ubuntu.img

INJECT_STAMP   := $(BUILD)/.injected
RESOURCE_STAMP := $(BUILD)/.resources_ready

GEM5 ?= $(HOME)/gem5/build/X86/gem5.opt

MECHANISMS := int sysenter syscall
REPEATS    ?= 1

TEST_BINARIES := $(BUILD)/test_int \
                 $(BUILD)/test_sysenter \
                 $(BUILD)/test_syscall

SIM_TARGETS := $(addprefix sim-,$(MECHANISMS))

.PHONY: all help build resources check-resources check-gem5 inject \
        run-all stats clean $(SIM_TARGETS)

all: build

help:
	@echo "Доступные цели:"
	@echo "  build        — собрать test_int / test_sysenter / test_syscall"
	@echo "  resources    — скачать ядро Linux и образ Ubuntu 18.04"
	@echo "  inject       — внедрить тестовые бинарники в образ диска"
	@echo "  sim-int      — прогон INT 0x80 ($(REPEATS) повторов)"
	@echo "  sim-sysenter — прогон SYSENTER ($(REPEATS) повторов)"
	@echo "  sim-syscall  — прогон SYSCALL ($(REPEATS) повторов)"
	@echo "  run-all      — все три механизма и сводная таблица"
	@echo "  stats        — агрегировать уже существующие stats.txt"
	@echo "  clean        — удалить build/ и results/ (ресурсы сохраняются)"
	@echo ""
	@echo "Переменные: GEM5, REPEATS, CC, CFLAGS, PYTHON"
	@echo "Требования: gem5 с X86, gcc-multilib, guestfish"

$(BUILD):
	mkdir -p "$@"

build: $(TEST_BINARIES)

$(BUILD)/test_int: src/test_int.c | $(BUILD)
	$(CC) -m32 $(CFLAGS) "$<" -o "$@"

$(BUILD)/test_sysenter: src/test_sysenter.c | $(BUILD)
	$(CC) -m32 $(CFLAGS) "$<" -o "$@"

$(BUILD)/test_syscall: src/test_syscall.c | $(BUILD)
	$(CC) -m64 $(CFLAGS) "$<" -o "$@"

check-gem5:
	@test -x "$(GEM5)" || { echo "ОШИБКА: gem5 не найден или не исполняемый: $(GEM5)"; exit 1; }

resources: $(RESOURCE_STAMP)

check-resources:
	@mkdir -p "$(RESOURCES)" "$(BUILD)"
	@if [[ ! -s "$(KERNEL)" || ! -s "$(DISK_IMG)" ]]; then \
		rm -f "$(RESOURCE_STAMP)"; \
	fi

$(RESOURCE_STAMP): scripts/obtain_resources.py | check-resources check-gem5
	@echo ""
	@echo ">>> Получение ресурсов gem5"
	@echo ">>> Каталог: $(RESOURCES)"
	@echo ""
	"$(GEM5)" scripts/obtain_resources.py \
		--out "$(RESOURCES)" \
		--disk-name "x86-ubuntu.img" \
		--kernel-name "vmlinux"
	@test -s "$(KERNEL)" || { echo "ОШИБКА: ядро не найдено: $(KERNEL)"; exit 1; }
	@test -s "$(DISK_IMG)" || { echo "ОШИБКА: образ не найден: $(DISK_IMG)"; exit 1; }
	@touch "$@"
	@echo ">>> Ресурсы успешно подготовлены"
	@ls -lh "$(KERNEL)" "$(DISK_IMG)"

inject: $(INJECT_STAMP)

$(INJECT_STAMP): $(TEST_BINARIES) $(RESOURCE_STAMP)
	@command -v guestfish >/dev/null 2>&1 || { echo "ОШИБКА: не найден guestfish"; exit 1; }
	@echo ">>> Внедрение тестовых бинарников в $(DISK_IMG)"
	guestfish --rw -a "$(DISK_IMG)" -m /dev/sda1 \
		upload "$(BUILD)/test_int" /root/test_int : \
		upload "$(BUILD)/test_sysenter" /root/test_sysenter : \
		upload "$(BUILD)/test_syscall" /root/test_syscall : \
		chmod 0755 /root/test_int : \
		chmod 0755 /root/test_sysenter : \
		chmod 0755 /root/test_syscall
	@touch "$@"

$(SIM_TARGETS): sim-%: build inject check-gem5 $(CONF)
	@mkdir -p "$(RESULTS)/$*"
	@set -e; \
	for i in $$(seq 1 $(REPEATS)); do \
		out="$(RESULTS)/$*/run$$i"; \
		mkdir -p "$$out"; \
		echo ">>> gem5 [CPU=Atomic] механизм=$* прогон $$i/$(REPEATS)"; \
		"$(GEM5)" --outdir="$$out" "$(CONF)" \
			--mechanism "$*" \
			--kernel "$(KERNEL)" \
			--disk-image "$(DISK_IMG)" || { \
				echo "!!! Прогон $*/$$i завершился с ошибкой"; \
				exit 1; \
			}; \
	done

run-all: $(SIM_TARGETS)
	$(MAKE) stats

stats:
	$(PYTHON) scripts/summarize.py --results "$(RESULTS)"

clean:
	rm -rf "$(BUILD)" "$(RESULTS)"
