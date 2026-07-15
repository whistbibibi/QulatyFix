#ifndef USB_CONF_H
#define USB_CONF_H

#include "stdlib.h"
#include "gd32f50x.h"

#define RX_FIFO_FS_SIZE             128U
#define TX0_FIFO_FS_SIZE            64U
#define TX1_FIFO_FS_SIZE            64U
#define TX2_FIFO_FS_SIZE            64U
#define TX3_FIFO_FS_SIZE            0U

#define USB_SOF_OUTPUT              0U
#define USB_LOW_POWER               0U

#define USE_DEVICE_MODE

#if defined(__GNUC__)
#define __ALIGN_END                 __attribute__((aligned(4U)))
#define __ALIGN_BEGIN
#ifndef __packed
#define __packed                    __attribute__((packed))
#endif
#else
#define __ALIGN_END
#define __ALIGN_BEGIN
#endif

#endif
