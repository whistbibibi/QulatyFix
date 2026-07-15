TARGET := gd32f503r_quality_fixture

CC := arm-none-eabi-gcc
OBJCOPY := arm-none-eabi-objcopy
SIZE := arm-none-eabi-size

BUILD_DIR := build
OPENOCD_INTERFACE ?= ../openocd/gd32f503r_jlink_base.cfg
LIB_ROOT := ../third_party/GD32F50x_Firmware_Library/Firmware
CMSIS_ROOT := $(LIB_ROOT)/CMSIS
DEVICE_ROOT := $(CMSIS_ROOT)/GD/GD32F50x
PERIPH_ROOT := $(LIB_ROOT)/GD32F50x_standard_peripheral
LDSCRIPT := gd32f503xg_flash_nolib.ld

DEFS := -DGD32F50X -DGD32F503
CPU_FLAGS := -mcpu=cortex-m33 -mthumb -mfloat-abi=softfp -mfpu=fpv5-sp-d16

INCLUDES := -I../can_rx/compat
INCLUDES += -I.
INCLUDES += -I$(CMSIS_ROOT)
INCLUDES += -I$(DEVICE_ROOT)/Include
INCLUDES += -I$(PERIPH_ROOT)/Include

CFLAGS := $(CPU_FLAGS) $(DEFS) $(INCLUDES)
CFLAGS += -Os -g3 -ffunction-sections -fdata-sections -fno-common
CFLAGS += -Wall -Wextra -std=gnu11

LDFLAGS := $(CPU_FLAGS) -T$(LDSCRIPT) -nostartfiles -nostdlib
LDFLAGS += -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map

VPATH := .
VPATH += $(DEVICE_ROOT)/Source/GCC
VPATH += $(DEVICE_ROOT)/Source
VPATH += $(PERIPH_ROOT)/Source

SRCS := main.c runtime.c
SRCS += startup_gd32f50x.S system_gd32f50x.c
SRCS += gd32f50x_adc.c gd32f50x_can.c gd32f50x_dbg.c gd32f50x_fmc.c
SRCS += gd32f50x_gpio.c gd32f50x_misc.c gd32f50x_pmu.c gd32f50x_rcu.c
SRCS += gd32f50x_syscfg.c gd32f50x_timer.c gd32f50x_usart.c

OBJS := $(addprefix $(BUILD_DIR)/,$(SRCS:=.o))

.PHONY: all clean flash flash-noreset flash-reset flash-boot0 clean

all: $(BUILD_DIR)/$(TARGET).elf $(BUILD_DIR)/$(TARGET).hex $(BUILD_DIR)/$(TARGET).bin
	$(SIZE) $(BUILD_DIR)/$(TARGET).elf

$(BUILD_DIR):
	mkdir -p $@

$(BUILD_DIR)/%.c.o: %.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/%.S.o: %.S | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/$(TARGET).elf: $(OBJS) $(LDSCRIPT)
	$(CC) $(OBJS) $(LDFLAGS) -o $@

$(BUILD_DIR)/$(TARGET).hex: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

$(BUILD_DIR)/$(TARGET).bin: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O binary $< $@

flash: all
	openocd -f $(OPENOCD_INTERFACE) -f ../openocd/gd32f503r_flash.tcl -c "init" -c "halt" -c "gd32f503_program_bin $(BUILD_DIR)/$(TARGET).bin $(shell wc -c < $(BUILD_DIR)/$(TARGET).bin) 0x08000000" -c "reset run" -c shutdown

flash-noreset: flash

flash-reset: all
	openocd -f $(OPENOCD_INTERFACE) -f ../openocd/gd32f503r_flash.tcl -c "reset_config srst_only separate srst_nogate srst_open_drain connect_assert_srst" -c "init" -c "reset halt" -c "gd32f503_program_bin $(BUILD_DIR)/$(TARGET).bin $(shell wc -c < $(BUILD_DIR)/$(TARGET).bin) 0x08000000" -c "reset run" -c shutdown

flash-boot0: all
	openocd -f $(OPENOCD_INTERFACE) -f ../openocd/gd32f503r_flash.tcl -c "init" -c "halt" -c "gd32f503_program_bin $(BUILD_DIR)/$(TARGET).bin $(shell wc -c < $(BUILD_DIR)/$(TARGET).bin) 0x08000000" -c "reset run" -c shutdown

clean:
	rm -rf $(BUILD_DIR)
