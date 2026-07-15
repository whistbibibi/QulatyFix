#include "gd32f50x.h"

#define PI_UART                 USART1
#define PI_UART_BAUD            115200U

#define MAIN_LOOP_DELAY_CYCLES  6000U
#define STATUS_PERIOD_LOOPS     800U
#define ADC_CHANNEL_COUNT       5U
#define UART_CMD_BUFFER_SIZE    32U

#define LED_GPIO                GPIOC
#define LED1_PIN                GPIO_PIN_7
#define LED2_PIN                GPIO_PIN_8
#define LED3_PIN                GPIO_PIN_9
#define LED_ALL_PINS            (LED1_PIN | LED2_PIN | LED3_PIN)

typedef struct {
    uint8_t bus;
    uint32_t count;
    uint32_t id;
    uint8_t is_extended;
    uint8_t is_remote;
    uint8_t length;
    uint8_t data[8];
} can_snapshot_t;

static const uint8_t g_adc_channels[ADC_CHANNEL_COUNT] = {
    ADC_CHANNEL_0,  /* PA0: ACC_L_DET / analog detect */
    ADC_CHANNEL_1,  /* PA1: BRAKE_LEFT_DET / analog detect */
    ADC_CHANNEL_4,  /* PA4: DC48V_DET */
    ADC_CHANNEL_5,  /* PA5: TB_5V_DET */
    ADC_CHANNEL_6   /* PA6: BR_5V_DET */
};

static const char *g_adc_names[ADC_CHANNEL_COUNT] = {
    "pa0", "pa1", "pa4", "pa5", "pa6"
};

static volatile can_snapshot_t g_last_can0;
static volatile can_snapshot_t g_last_can1;
static volatile uint32_t g_can_error;
static char g_uart_cmd_buffer[UART_CMD_BUFFER_SIZE];
static uint32_t g_uart_cmd_length;

static void delay(volatile uint32_t cycles)
{
    while(cycles--) {
        __NOP();
    }
}

static void led_init(void)
{
    rcu_periph_clock_enable(RCU_GPIOC);
    gpio_mode_set(LED_GPIO, GPIO_MODE_OUTPUT, GPIO_PUPD_NONE, LED_ALL_PINS);
    gpio_output_options_set(LED_GPIO, GPIO_OTYPE_PP, GPIO_OSPEED_LEVEL3, LED_ALL_PINS);
    gpio_bit_reset(LED_GPIO, LED_ALL_PINS);
}

static void led_toggle(uint32_t pin)
{
    gpio_bit_write(LED_GPIO, pin, (bit_status)(1U - gpio_input_bit_get(LED_GPIO, pin)));
}

static void uart_putc(char c)
{
    while(RESET == usart_flag_get(PI_UART, USART_FLAG_TBE)) {
    }
    usart_data_transmit(PI_UART, (uint16_t)c);
}

static void uart_puts(const char *text)
{
    while('\0' != *text) {
        uart_putc(*text++);
    }
}

static void uart_put_u32(uint32_t value)
{
    char buffer[10];
    uint32_t index = 0U;

    if(0U == value) {
        uart_putc('0');
        return;
    }

    while((value > 0U) && (index < sizeof(buffer))) {
        buffer[index++] = (char)('0' + (value % 10U));
        value /= 10U;
    }

    while(index > 0U) {
        uart_putc(buffer[--index]);
    }
}

static void uart_put_hex8(uint8_t value)
{
    static const char hex[] = "0123456789ABCDEF";
    uart_putc(hex[(value >> 4U) & 0x0FU]);
    uart_putc(hex[value & 0x0FU]);
}

static void uart_put_hex_nibble(uint8_t value)
{
    static const char hex[] = "0123456789ABCDEF";
    uart_putc(hex[value & 0x0FU]);
}

static void uart_put_hex32(uint32_t value)
{
    uint32_t shift;

    for(shift = 28U; shift <= 28U; shift -= 4U) {
        uart_put_hex_nibble((uint8_t)((value >> shift) & 0x0FU));
        if(0U == shift) {
            break;
        }
    }
}

static int streq(const char *lhs, const char *rhs)
{
    while(('\0' != *lhs) && ('\0' != *rhs)) {
        if(*lhs != *rhs) {
            return 0;
        }
        lhs++;
        rhs++;
    }

    return (*lhs == '\0') && (*rhs == '\0');
}

static void pi_uart_init(void)
{
    rcu_periph_clock_enable(RCU_GPIOA);
    rcu_periph_clock_enable(RCU_USART1);

    /* Board route: GD32 PA2/USART1_TX -> OrangePi PI6/UART2_RX,
       GD32 PA3/USART1_RX <- OrangePi PI5/UART2_TX. */
    gpio_mode_set(GPIOA, GPIO_MODE_AF, GPIO_PUPD_PULLUP, GPIO_PIN_2 | GPIO_PIN_3);
    gpio_output_options_set(GPIOA, GPIO_OTYPE_PP, GPIO_OSPEED_LEVEL3, GPIO_PIN_2 | GPIO_PIN_3);
    gpio_af_set(GPIOA, GPIO_AF_0, GPIO_PIN_2 | GPIO_PIN_3);

    usart_deinit(PI_UART);
    usart_baudrate_set(PI_UART, PI_UART_BAUD);
    usart_word_length_set(PI_UART, USART_WL_8BIT);
    usart_stop_bit_set(PI_UART, USART_STB_1BIT);
    usart_parity_config(PI_UART, USART_PM_NONE);
    usart_transmit_config(PI_UART, USART_TRANSMIT_ENABLE);
    usart_receive_config(PI_UART, USART_RECEIVE_ENABLE);
    usart_enable(PI_UART);
}

static void adc_init(void)
{
    rcu_periph_clock_enable(RCU_GPIOA);
    rcu_periph_clock_enable(RCU_ADC0);
    rcu_adc_clock_config(RCU_CKADC_CKAPB2_DIV8);

    gpio_mode_set(GPIOA, GPIO_MODE_ANALOG, GPIO_PUPD_NONE,
                  GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_6);

    adc_deinit(ADC0);
    adc_resolution_config(ADC0, ADC_RESOLUTION_12B);
    adc_data_alignment_config(ADC0, ADC_DATAALIGN_RIGHT);
    adc_special_function_config(ADC0, ADC_SCAN_MODE, DISABLE);
    adc_channel_length_config(ADC0, ADC_ROUTINE_CHANNEL, 1U);
    adc_external_trigger_config(ADC0, ADC_ROUTINE_CHANNEL, EXTERNAL_TRIGGER_DISABLE);
    adc_enable(ADC0);
    delay(20000U);
}

static uint16_t adc_read_channel(uint8_t channel)
{
    adc_routine_channel_config(ADC0, 0U, channel, ADC_SAMPLETIME_239POINT5);
    adc_flag_clear(ADC0, ADC_FLAG_EORC);
    adc_software_trigger_enable(ADC0, ADC_ROUTINE_CHANNEL);

    while(RESET == adc_flag_get(ADC0, ADC_FLAG_EORC)) {
    }

    return adc_routine_data_read(ADC0);
}

static void can_gpio_config(void)
{
    rcu_periph_clock_enable(RCU_CAN0);
    rcu_periph_clock_enable(RCU_CAN1);
    rcu_periph_clock_enable(RCU_GPIOB);

    /* CAN0: PB8 RX, PB9 TX. CAN1: PB12 RX, PB13 TX. */
    gpio_mode_set(GPIOB, GPIO_MODE_AF, GPIO_PUPD_NONE,
                  GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_12 | GPIO_PIN_13);
    gpio_output_options_set(GPIOB, GPIO_OTYPE_PP, GPIO_OSPEED_LEVEL3,
                            GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_12 | GPIO_PIN_13);
    gpio_af_set(GPIOB, GPIO_AF_3, GPIO_PIN_8 | GPIO_PIN_9 | GPIO_PIN_12 | GPIO_PIN_13);
}

static void can_one_config(uint32_t can_periph)
{
    can_parameter_struct can_parameter;

    can_struct_para_init(CAN_INIT_STRUCT, &can_parameter);
    can_deinit(can_periph);

    can_parameter.time_triggered = DISABLE;
    can_parameter.auto_bus_off_recovery = ENABLE;
    can_parameter.auto_wake_up = DISABLE;
    can_parameter.auto_retrans = ENABLE;
    can_parameter.rec_fifo_overwrite = DISABLE;
    can_parameter.trans_fifo_order = DISABLE;
    can_parameter.working_mode = CAN_NORMAL_MODE;
    can_parameter.resync_jump_width = CAN_BT_SJW_1TQ;
    can_parameter.time_segment_1 = CAN_BT_BS1_10TQ;
    can_parameter.time_segment_2 = CAN_BT_BS2_3TQ;
    can_parameter.prescaler = 36U; /* 500 kbit/s with current system clock setup. */

    if(ERROR == can_init(can_periph, &can_parameter)) {
        g_can_error = 1U;
    }
}

static void can_init_all(void)
{
    can_gpio_config();
    can_one_config(CAN0);
    can_one_config(CAN1);

    can1_filter_start_bank(14U);
    can_filter_mask_mode_init(0x000U, 0x000U, CAN_STANDARD_FIFO0, 0U);
    can_filter_mask_mode_init(0x00000000U, 0x00000000U, CAN_EXTENDED_FIFO0, 1U);
    can_filter_mask_mode_init(0x000U, 0x000U, CAN_STANDARD_FIFO0, 14U);
    can_filter_mask_mode_init(0x00000000U, 0x00000000U, CAN_EXTENDED_FIFO0, 15U);
}

static void can_snapshot(uint8_t bus, volatile can_snapshot_t *snapshot,
                         const can_receive_message_struct *message)
{
    uint8_t i;

    snapshot->bus = bus;
    snapshot->is_extended = (CAN_FF_EXTENDED == message->rx_ff) ? 1U : 0U;
    snapshot->is_remote = (CAN_FT_REMOTE == message->rx_ft) ? 1U : 0U;
    snapshot->id = snapshot->is_extended ? message->rx_efid : message->rx_sfid;
    snapshot->length = message->rx_dlen;

    for(i = 0U; i < 8U; i++) {
        snapshot->data[i] = (i < message->rx_dlen) ? message->rx_data[i] : 0U;
    }

    snapshot->count++;
}

static void uart_print_can(const volatile can_snapshot_t *snapshot)
{
    uint8_t i;

    uart_puts("CAN,bus=");
    uart_put_u32(snapshot->bus);
    uart_puts(",count=");
    uart_put_u32(snapshot->count);
    uart_puts(",type=");
    uart_puts(snapshot->is_extended ? "ext" : "std");
    uart_puts(",id=0x");
    uart_put_hex32(snapshot->id);
    uart_puts(",rtr=");
    uart_put_u32(snapshot->is_remote);
    uart_puts(",len=");
    uart_put_u32(snapshot->length);
    uart_puts(",data=");

    for(i = 0U; i < snapshot->length && i < 8U; i++) {
        uart_put_hex8(snapshot->data[i]);
    }

    uart_puts("\n");
}

static void can_poll_one(uint32_t can_periph, uint8_t bus, volatile can_snapshot_t *snapshot)
{
    can_receive_message_struct message;

    if(can_receive_message_length_get(can_periph, CAN_FIFO0) > 0U) {
        can_struct_para_init(CAN_RX_MESSAGE_STRUCT, &message);
        can_message_receive(can_periph, CAN_FIFO0, &message);
        can_snapshot(bus, snapshot, &message);
        uart_print_can(snapshot);
        led_toggle(LED2_PIN);
    }
}

static void uart_print_status(uint32_t sequence)
{
    uint32_t i;

    uart_puts("STAT,seq=");
    uart_put_u32(sequence);
    uart_puts(",can0=");
    uart_put_u32(g_last_can0.count);
    uart_puts(",can1=");
    uart_put_u32(g_last_can1.count);
    uart_puts(",can_err=");
    uart_put_u32(g_can_error);

    for(i = 0U; i < ADC_CHANNEL_COUNT; i++) {
        uart_putc(',');
        uart_puts(g_adc_names[i]);
        uart_putc('=');
        uart_put_u32(adc_read_channel(g_adc_channels[i]));
    }

    uart_puts("\n");
}

static void handle_uart_command(char *line)
{
    if(streq(line, "PING")) {
        uart_puts("PONG\n");
    } else if(streq(line, "ID?")) {
        uart_puts("ID,gd32f503r_quality_fixture,uart=usart1,baud=115200\n");
    } else if(streq(line, "STAT?")) {
        uart_print_status(0U);
    } else {
        uart_puts("ERR,unknown_command\n");
    }
}

static void uart_command_poll(void)
{
    char c;

    while(SET == usart_flag_get(PI_UART, USART_FLAG_RBNE)) {
        c = (char)(usart_data_receive(PI_UART) & 0xFFU);

        if('\r' == c) {
            continue;
        }

        if('\n' == c) {
            if(g_uart_cmd_length > 0U) {
                g_uart_cmd_buffer[g_uart_cmd_length] = '\0';
                handle_uart_command(g_uart_cmd_buffer);
                g_uart_cmd_length = 0U;
            }
            continue;
        }

        if(g_uart_cmd_length < (UART_CMD_BUFFER_SIZE - 1U)) {
            g_uart_cmd_buffer[g_uart_cmd_length++] = c;
        } else {
            g_uart_cmd_length = 0U;
            uart_puts("ERR,command_too_long\n");
        }
    }
}

int main(void)
{
    uint32_t loop_count = 0U;
    uint32_t status_sequence = 1U;

    led_init();
    pi_uart_init();
    gpio_bit_set(LED_GPIO, LED1_PIN);
    uart_puts("BOOT,stage=uart,gd32f503r_quality_fixture,uart=usart1,baud=115200\n");

    adc_init();
    uart_puts("BOOT,stage=adc\n");

    can_init_all();
    uart_puts("BOOT,stage=can,can=500k\n");

    uart_puts("BOOT,stage=ready,gd32f503r_quality_fixture\n");

    while(1) {
        uart_command_poll();
        can_poll_one(CAN0, 0U, &g_last_can0);
        can_poll_one(CAN1, 1U, &g_last_can1);

        loop_count++;
        if(loop_count >= STATUS_PERIOD_LOOPS) {
            loop_count = 0U;
            uart_print_status(status_sequence++);
            led_toggle(LED3_PIN);
        }

        delay(MAIN_LOOP_DELAY_CYCLES);
    }
}
