#include "usb_cdc_debug.h"

#include "cdc_acm_core.h"
#include "drv_usb_hw.h"
#include "usbd_core.h"
#include "usbd_conf.h"

#define USB_TX_TIMEOUT_LOOPS        1000000U

usb_core_driver cdc_acm;

void usb_debug_init(void)
{
    usb_rcu_config();
    usb_timer_init();
    usbd_init(&cdc_acm, &cdc_desc, &cdc_class);
    usb_intr_config();
}

static usb_cdc_handler *usb_debug_handler(void)
{
    if(USBD_CONFIGURED != cdc_acm.dev.cur_status) {
        return 0;
    }

    return (usb_cdc_handler *)cdc_acm.dev.class_data[CDC_COM_INTERFACE];
}

static void usb_debug_arm_receive(usb_cdc_handler *cdc)
{
    if((0 == cdc) || (0U != cdc->receive_length) || (0U == cdc->packet_receive)) {
        return;
    }

    cdc->packet_receive = 0U;
    usbd_ep_recev(&cdc_acm, CDC_DATA_OUT_EP, (uint8_t *)(cdc->data), USB_CDC_DATA_PACKET_SIZE);
}

static void usb_debug_write_chunk(const uint8_t *data, uint32_t length)
{
    usb_cdc_handler *cdc = usb_debug_handler();
    uint32_t timeout = USB_TX_TIMEOUT_LOOPS;

    if((0 == cdc) || (0U == length)) {
        return;
    }

    while((0U == cdc->packet_sent) && (timeout > 0U)) {
        timeout--;
    }

    if(0U == cdc->packet_sent) {
        return;
    }

    cdc->packet_sent = 0U;
    usbd_ep_send(&cdc_acm, CDC_DATA_IN_EP, (uint8_t *)data, length);
}

void usb_debug_poll(void)
{
    usb_cdc_handler *cdc = usb_debug_handler();

    if(0 == cdc) {
        return;
    }

    usb_debug_arm_receive(cdc);
}

uint32_t usb_debug_read(uint8_t *buffer, uint32_t max_length)
{
    usb_cdc_handler *cdc = usb_debug_handler();
    uint32_t length;
    uint32_t i;

    if((0 == cdc) || (0 == buffer) || (0U == max_length) || (0U == cdc->receive_length)) {
        return 0U;
    }

    length = cdc->receive_length;
    if(length > max_length) {
        length = max_length;
    }

    for(i = 0U; i < length; i++) {
        buffer[i] = cdc->data[i];
    }

    cdc->receive_length = 0U;
    usb_debug_arm_receive(cdc);
    return length;
}

void usb_debug_putc(char c)
{
    uint8_t value = (uint8_t)c;

    usb_debug_write_chunk(&value, 1U);
}

void usb_debug_puts(const char *s)
{
    const char *start;
    uint32_t length;

    while('\0' != *s) {
        if('\n' == *s) {
            usb_debug_putc('\r');
            usb_debug_putc('\n');
            s++;
            continue;
        }

        start = s;
        length = 0U;
        while(('\0' != *s) && ('\n' != *s) && (length < USB_CDC_DATA_PACKET_SIZE)) {
            s++;
            length++;
        }

        usb_debug_write_chunk((const uint8_t *)start, length);
    }
}

static void usb_debug_put_hex_digit(uint8_t value)
{
    char c;

    value &= 0x0FU;
    if(value < 10U) {
        c = (char)('0' + value);
    } else {
        c = (char)('A' + value - 10U);
    }
    usb_debug_putc(c);
}

void usb_debug_put_hex8(uint8_t value)
{
    usb_debug_put_hex_digit(value >> 4U);
    usb_debug_put_hex_digit(value);
}

void usb_debug_put_hex32(uint32_t value)
{
    uint8_t shift;

    for(shift = 28U; shift <= 28U; shift -= 4U) {
        usb_debug_put_hex_digit((uint8_t)(value >> shift));
        if(0U == shift) {
            break;
        }
    }
}

void usb_debug_put_u32(uint32_t value)
{
    char buf[10];
    uint8_t i = 0U;

    if(0U == value) {
        usb_debug_putc('0');
        return;
    }

    while((value > 0U) && (i < sizeof(buf))) {
        buf[i++] = (char)('0' + (value % 10U));
        value /= 10U;
    }

    while(i > 0U) {
        usb_debug_putc(buf[--i]);
    }
}
