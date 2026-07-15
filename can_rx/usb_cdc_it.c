#include "cdc_acm_core.h"
#include "drv_usbd_int.h"

extern usb_core_driver cdc_acm;
extern void usb_timer_irq(void);

void USBFS_IRQHandler(void)
{
    usbd_isr(&cdc_acm);
}

void TIMER2_IRQHandler(void)
{
    usb_timer_irq();
}
