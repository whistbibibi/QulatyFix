typedef unsigned int uint32_t;

#define REG32(addr) (*(volatile uint32_t *)(addr))

#define RCU_BASE        0x40021000UL
#define RCU_APB2EN      REG32(RCU_BASE + 0x18UL)
#define RCU_APB2EN_PCEN (1UL << 4)

#define GPIOC_BASE      0x40011000UL
#define GPIO_CTL        REG32(GPIOC_BASE + 0x00UL)
#define GPIO_OMODE      REG32(GPIOC_BASE + 0x04UL)
#define GPIO_OSPD       REG32(GPIOC_BASE + 0x08UL)
#define GPIO_PUD        REG32(GPIOC_BASE + 0x0CUL)
#define GPIO_BOP        REG32(GPIOC_BASE + 0x18UL)
#define GPIO_BC         REG32(GPIOC_BASE + 0x28UL)

#define LED_MASK        ((1UL << 7) | (1UL << 8) | (1UL << 9))
#define LED_DELAY       600000UL

static void delay(volatile uint32_t cycles)
{
    while(cycles--) {
        __asm volatile("nop");
    }
}

static void leds_init(void)
{
    RCU_APB2EN |= RCU_APB2EN_PCEN;

    GPIO_CTL &= ~((3UL << (7U * 2U)) | (3UL << (8U * 2U)) | (3UL << (9U * 2U)));
    GPIO_CTL |=  ((1UL << (7U * 2U)) | (1UL << (8U * 2U)) | (1UL << (9U * 2U)));

    GPIO_OMODE &= ~LED_MASK;
    GPIO_OSPD |=  ((3UL << (7U * 2U)) | (3UL << (8U * 2U)) | (3UL << (9U * 2U)));
    GPIO_PUD &= ~((3UL << (7U * 2U)) | (3UL << (8U * 2U)) | (3UL << (9U * 2U)));
    GPIO_BC = LED_MASK;
}

int main(void)
{
    leds_init();

    while(1) {
        GPIO_BOP = (1UL << 7);
        GPIO_BC = (1UL << 8) | (1UL << 9);
        delay(LED_DELAY);

        GPIO_BOP = (1UL << 8);
        GPIO_BC = (1UL << 7) | (1UL << 9);
        delay(LED_DELAY);

        GPIO_BOP = (1UL << 9);
        GPIO_BC = (1UL << 7) | (1UL << 8);
        delay(LED_DELAY);
    }
}
