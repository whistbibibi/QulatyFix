#ifndef USB_CDC_DEBUG_H
#define USB_CDC_DEBUG_H

#include "gd32f50x.h"

void usb_debug_init(void);
void usb_debug_poll(void);
uint32_t usb_debug_read(uint8_t *buffer, uint32_t max_length);
void usb_debug_putc(char c);
void usb_debug_puts(const char *s);
void usb_debug_put_hex8(uint8_t value);
void usb_debug_put_hex32(uint32_t value);
void usb_debug_put_u32(uint32_t value);

#endif
