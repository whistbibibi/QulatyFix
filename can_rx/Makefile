TARGET := gd32f503r_can_rx

CC := arm-none-eabi-gcc
OBJCOPY := arm-none-eabi-objcopy
SIZE := arm-none-eabi-size

BUILD_DIR := build
OPENOCD_INTERFACE ?= ../openocd/gd32f503r_gdlink.cfg
LIB_ROOT := ../third_party/GD32F50x_Firmware_Library/Firmware
CMSIS_ROOT := $(LIB_ROOT)/CMSIS
DEVICE_ROOT := $(CMSIS_ROOT)/GD/GD32F50x
PERIPH_ROOT := $(LIB_ROOT)/GD32F50x_standard_peripheral
USB_ROOT := $(LIB_ROOT)/GD32F50x_usbfs_library
USB_CDC_DEMO_ROOT := ../GD32F503R_START_Demo_Suites/Projects/06_USB_FS/USB_Device_CDC
LDSCRIPT := gd32f503xg_flash_nolib.ld

DEFS := -DGD32F50X -DGD32F503
CPU_FLAGS := -mcpu=cortex-m33 -mthumb -mfloat-abi=softfp -mfpu=fpv5-sp-d16

INCLUDES := -Icompat
INCLUDES += -I.
INCLUDES += -I$(CMSIS_ROOT)
INCLUDES += -I$(DEVICE_ROOT)/Include
INCLUDES += -I$(PERIPH_ROOT)/Include
INCLUDES += -I$(USB_ROOT)/driver/Include
INCLUDES += -I$(USB_ROOT)/device/core/Include
INCLUDES += -I$(USB_ROOT)/device/class/cdc/Include
INCLUDES += -I$(USB_ROOT)/ustd/common
INCLUDES += -I$(USB_ROOT)/ustd/class/cdc

CFLAGS := $(CPU_FLAGS) $(DEFS) $(INCLUDES)
CFLAGS += -Os -g3 -ffunction-sections -fdata-sections -fno-common
CFLAGS += -Wall -Wextra -std=gnu11

LDFLAGS := $(CPU_FLAGS) -T$(LDSCRIPT) -nostartfiles -nostdlib
LDFLAGS += -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map

VPATH := .
VPATH += $(DEVICE_ROOT)/Source/GCC
VPATH += $(DEVICE_ROOT)/Source
VPATH += $(PERIPH_ROOT)/Source
VPATH += $(USB_ROOT)/driver/Source
VPATH += $(USB_ROOT)/device/core/Source
VPATH += $(USB_ROOT)/device/class/cdc/Source
VPATH += $(USB_CDC_DEMO_ROOT)/src

SRCS := main.c runtime.c usb_cdc_debug.c usb_cdc_it.c
SRCS += startup_gd32f50x.S system_gd32f50x.c
SRCS += gd32f50x_can.c gd32f50x_dbg.c gd32f50x_fmc.c gd32f50x_gpio.c
SRCS += gd32f50x_misc.c gd32f50x_pmu.c gd32f50x_rcu.c gd32f50x_usart.c
SRCS += gd32f50x_timer.c
SRCS += drv_usb_core.c drv_usb_dev.c drv_usbd_int.c
SRCS += usbd_core.c usbd_enum.c usbd_transc.c cdc_acm_core.c gd32f50x_hw.c

OBJS := $(addprefix $(BUILD_DIR)/,$(SRCS:=.o))

.PHONY: all clean flash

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
	openocd -f $(OPENOCD_INTERFACE) -f ../openocd/gd32f503r_flash.tcl -c "gd32f503_program_bin $(BUILD_DIR)/$(TARGET).bin $(shell wc -c < $(BUILD_DIR)/$(TARGET).bin) 0x08000000" -c "reset run" -c shutdown

clean:
	rm -rf $(BUILD_DIR)
