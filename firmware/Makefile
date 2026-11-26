CROSS ?= arm-none-eabi-
HOSTCC ?= cc
CFLAGS := -mcpu=cortex-m0plus -mthumb -Os -ffreestanding -ffunction-sections -fdata-sections -Wall -Wextra -Werror

all: protection.hex

protection.elf: protection.c protection.h stm32g031.c startup.S stm32g031.ld
	$(CROSS)gcc $(CFLAGS) -nostdlib -T stm32g031.ld -Wl,--gc-sections -o $@ startup.S protection.c stm32g031.c -lgcc

protection.hex: protection.elf
	$(CROSS)objcopy -O ihex $< $@

test:
	$(HOSTCC) -std=c11 -Wall -Wextra -Werror -o /tmp/ltc3890-supervisor-test protection.c test_protection.c
	/tmp/ltc3890-supervisor-test

.PHONY: all test
