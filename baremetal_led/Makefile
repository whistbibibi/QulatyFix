TARGET := gd32f503r_led

CC := arm-none-eabi-gcc
OBJCOPY := arm-none-eabi-objcopy
SIZE := arm-none-eabi-size

BUILD_DIR := build
OPENOCD_INTERFACE ?= ../openocd/gd32f503r_gdlink.cfg
LDSCRIPT := gd32f503xg_flash.ld

CFLAGS := -mcpu=cortex-m33 -mthumb -mfloat-abi=softfp -mfpu=fpv5-sp-d16
CFLAGS += -Os -g3 -ffunction-sections -fdata-sections -fno-common
CFLAGS += -Wall -Wextra -std=gnu11

LDFLAGS := -T$(LDSCRIPT) -nostartfiles -nostdlib
LDFLAGS += -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map

SRCS := startup_gd32f503.s main.c
OBJS := $(addprefix $(BUILD_DIR)/,$(SRCS:=.o))

.PHONY: all clean flash

all: $(BUILD_DIR)/$(TARGET).elf $(BUILD_DIR)/$(TARGET).hex $(BUILD_DIR)/$(TARGET).bin
	$(SIZE) $(BUILD_DIR)/$(TARGET).elf

$(BUILD_DIR):
	mkdir -p $@

$(BUILD_DIR)/%.c.o: %.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/%.s.o: %.s | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/$(TARGET).elf: $(OBJS) $(LDSCRIPT)
	$(CC) $(CFLAGS) $(OBJS) $(LDFLAGS) -o $@

$(BUILD_DIR)/$(TARGET).hex: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

$(BUILD_DIR)/$(TARGET).bin: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O binary $< $@

flash: all
	openocd -f $(OPENOCD_INTERFACE) -f ../openocd/gd32f503r_flash.tcl -c "gd32f503_program_bin $(BUILD_DIR)/$(TARGET).bin $(shell wc -c < $(BUILD_DIR)/$(TARGET).bin) 0x08000000" -c "reset run" -c shutdown

clean:
	rm -rf $(BUILD_DIR)
