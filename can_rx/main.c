#include "gd32f50x.h"
#include "usb_cdc_debug.h"

#define CAN_RX_BAUD_1M          1000000U
#define CAN_RX_BAUD_500K        500000U
#define CAN_RX_BAUD             CAN_RX_BAUD_500K
#define CAN_RX_PERIPH           CAN1
#define MAIN_LOOP_DELAY_CYCLES  5000U
#define USB_HEARTBEAT_LOOPS     200000U
#define CAN_TX_TIMEOUT_LOOPS    200000U
#define USB_CMD_BUFFER_SIZE     96U
#define USB_RX_CHUNK_SIZE       64U

#define LED_GPIO                GPIOC
#define LED1_PIN                GPIO_PIN_7
#define LED2_PIN                GPIO_PIN_8
#define LED3_PIN                GPIO_PIN_9
#define LED_ALL_PINS            (LED1_PIN | LED2_PIN | LED3_PIN)

typedef struct {
    volatile uint32_t count;
    volatile uint32_t id;
    volatile uint8_t is_extended;
    volatile uint8_t is_remote;
    volatile uint8_t length;
    volatile uint8_t data[8];
} can_rx_snapshot_t;

volatile can_rx_snapshot_t g_last_can_rx;
volatile uint32_t g_can_error;

static char g_usb_cmd_buffer[USB_CMD_BUFFER_SIZE];
static uint32_t g_usb_cmd_length;
static uint8_t g_usb_cmd_overflow;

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

static void led_on(uint32_t pin)
{
    gpio_bit_set(LED_GPIO, pin);
}

static void led_off(uint32_t pin)
{
    gpio_bit_reset(LED_GPIO, pin);
}

static void led_toggle(uint32_t pin)
{
    gpio_bit_write(LED_GPIO, pin, (bit_status)(1U - gpio_input_bit_get(LED_GPIO, pin)));
}

static void usb_print_can_message(const can_receive_message_struct *message)
{
    uint8_t i;

    usb_debug_puts("CAN ");
    if(CAN_FF_EXTENDED == message->rx_ff) {
        usb_debug_puts("ext id=0x");
        usb_debug_put_hex32(message->rx_efid);
    } else {
        usb_debug_puts("std id=0x");
        usb_debug_put_hex32(message->rx_sfid);
    }

    usb_debug_puts(" len=");
    usb_debug_put_u32(message->rx_dlen);
    usb_debug_puts(" data=");

    for(i = 0U; i < message->rx_dlen && i < 8U; i++) {
        if(i > 0U) {
            usb_debug_putc(' ');
        }
        usb_debug_put_hex8(message->rx_data[i]);
    }

    if(CAN_FT_REMOTE == message->rx_ft) {
        usb_debug_puts(" remote");
    }

    usb_debug_puts(" count=");
    usb_debug_put_u32(g_last_can_rx.count);
    usb_debug_puts("\n");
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

static int parse_u32_decimal(const char *text, uint32_t *value)
{
    uint32_t result = 0U;

    if(('\0' == *text) || (0 == value)) {
        return 0;
    }

    while('\0' != *text) {
        if((*text < '0') || (*text > '9')) {
            return 0;
        }
        result = (result * 10U) + (uint32_t)(*text - '0');
        text++;
    }

    *value = result;
    return 1;
}

static int hex_digit_value(char c)
{
    if((c >= '0') && (c <= '9')) {
        return (int)(c - '0');
    }
    if((c >= 'A') && (c <= 'F')) {
        return (int)(10 + c - 'A');
    }
    if((c >= 'a') && (c <= 'f')) {
        return (int)(10 + c - 'a');
    }

    return -1;
}

static int parse_u32_hex(const char *text, uint32_t *value)
{
    uint32_t result = 0U;
    int digit;

    if(('\0' == *text) || (0 == value)) {
        return 0;
    }

    if(('0' == text[0]) && (('x' == text[1]) || ('X' == text[1]))) {
        text += 2;
    }

    if('\0' == *text) {
        return 0;
    }

    while('\0' != *text) {
        digit = hex_digit_value(*text);
        if(digit < 0) {
            return 0;
        }
        result = (result << 4U) | (uint32_t)digit;
        text++;
    }

    *value = result;
    return 1;
}

static int parse_u8_hex(const char *text, uint8_t *value)
{
    uint32_t result = 0U;

    if((0 == value) || (0 == parse_u32_hex(text, &result)) || (result > 0xFFU)) {
        return 0;
    }

    *value = (uint8_t)result;
    return 1;
}

static uint32_t tokenize(char *line, char **tokens, uint32_t max_tokens)
{
    uint32_t count = 0U;

    while(('\0' != *line) && (count < max_tokens)) {
        while((' ' == *line) || ('\t' == *line)) {
            line++;
        }

        if('\0' == *line) {
            break;
        }

        tokens[count++] = line;

        while(('\0' != *line) && (' ' != *line) && ('\t' != *line)) {
            line++;
        }

        if('\0' == *line) {
            break;
        }

        *line = '\0';
        line++;
    }

    return count;
}

static void usb_print_tx_result(uint8_t is_extended, uint32_t can_id, const uint8_t *data, uint8_t length, uint8_t mailbox)
{
    uint8_t i;

    usb_debug_puts("TX ok ");
    usb_debug_puts(is_extended ? "ext" : "std");
    usb_debug_puts(" id=0x");
    usb_debug_put_hex32(can_id);
    usb_debug_puts(" len=");
    usb_debug_put_u32(length);
    usb_debug_puts(" data=");

    for(i = 0U; i < length; i++) {
        if(i > 0U) {
            usb_debug_putc(' ');
        }
        usb_debug_put_hex8(data[i]);
    }

    usb_debug_puts(" mailbox=");
    usb_debug_put_u32(mailbox);
    usb_debug_puts("\n");
}

static void usb_print_error(const char *reason)
{
    usb_debug_puts("ERR ");
    usb_debug_puts(reason);
    usb_debug_puts("\n");
}

static int can_send_frame(uint8_t is_extended, uint32_t can_id, const uint8_t *data, uint8_t length, uint8_t *mailbox_out)
{
    can_transmit_message_struct tx_message;
    can_transmit_state_enum state;
    uint32_t timeout = CAN_TX_TIMEOUT_LOOPS;
    uint8_t mailbox;
    uint8_t i;

    if(length > 8U) {
        return 0;
    }

    if((0U == is_extended) && (can_id > 0x7FFU)) {
        return 0;
    }

    if((0U != is_extended) && (can_id > 0x1FFFFFFFU)) {
        return 0;
    }

    can_struct_para_init(CAN_TX_MESSAGE_STRUCT, &tx_message);
    tx_message.tx_ff = is_extended ? CAN_FF_EXTENDED : CAN_FF_STANDARD;
    tx_message.tx_ft = CAN_FT_DATA;
    tx_message.tx_dlen = length;
    tx_message.tx_sfid = can_id;
    tx_message.tx_efid = can_id;

    for(i = 0U; i < length; i++) {
        tx_message.tx_data[i] = data[i];
    }

    mailbox = can_message_transmit(CAN_RX_PERIPH, &tx_message);
    if(CAN_NOMAILBOX == mailbox) {
        return 0;
    }

    do {
        state = can_transmit_states(CAN_RX_PERIPH, mailbox);
        if(CAN_TRANSMIT_OK == state) {
            if(0 != mailbox_out) {
                *mailbox_out = mailbox;
            }
            return 1;
        }
        if(CAN_TRANSMIT_FAILED == state) {
            return 0;
        }
        timeout--;
    } while(timeout > 0U);

    return 0;
}

static void handle_tx_command(char **tokens, uint32_t token_count)
{
    uint8_t is_extended;
    uint32_t can_id;
    uint32_t length_value;
    uint8_t data[8];
    uint8_t length;
    uint8_t mailbox;
    uint32_t i;

    if(token_count < 4U) {
        usb_print_error("usage: TX STD|EXT <id_hex> <len> [data...]");
        return;
    }

    if(streq(tokens[1], "STD")) {
        is_extended = 0U;
    } else if(streq(tokens[1], "EXT")) {
        is_extended = 1U;
    } else {
        usb_print_error("frame type must be STD or EXT");
        return;
    }

    if(0 == parse_u32_hex(tokens[2], &can_id)) {
        usb_print_error("invalid CAN ID");
        return;
    }

    if((0 == parse_u32_decimal(tokens[3], &length_value)) || (length_value > 8U)) {
        usb_print_error("length must be 0..8");
        return;
    }
    length = (uint8_t)length_value;

    if(token_count != (uint32_t)(4U + length)) {
        usb_print_error("data byte count does not match length");
        return;
    }

    for(i = 0U; i < length; i++) {
        if(0 == parse_u8_hex(tokens[4U + i], &data[i])) {
            usb_print_error("invalid data byte");
            return;
        }
    }

    if(0 == can_send_frame(is_extended, can_id, data, length, &mailbox)) {
        usb_print_error("CAN transmit failed");
        return;
    }

    usb_print_tx_result(is_extended, can_id, data, length, mailbox);
    led_toggle(LED2_PIN);
}

static void handle_usb_command(char *line)
{
    char *tokens[16];
    uint32_t token_count;

    token_count = tokenize(line, tokens, 16U);
    if(0U == token_count) {
        return;
    }

    if(streq(tokens[0], "PING")) {
        usb_debug_puts("PONG\n");
        return;
    }

    if(streq(tokens[0], "HELP")) {
        usb_debug_puts("CMD TX STD|EXT <id_hex> <len> [data_hex...]\n");
        usb_debug_puts("CMD PING\n");
        return;
    }

    if(streq(tokens[0], "TX")) {
        handle_tx_command(tokens, token_count);
        return;
    }

    usb_print_error("unknown command");
}

static void usb_command_poll(void)
{
    uint8_t chunk[USB_RX_CHUNK_SIZE];
    uint32_t length;
    uint32_t i;
    char c;

    usb_debug_poll();
    length = usb_debug_read(chunk, sizeof(chunk));
    if(0U == length) {
        return;
    }

    for(i = 0U; i < length; i++) {
        c = (char)chunk[i];

        if('\r' == c) {
            continue;
        }

        if('\n' == c) {
            if(g_usb_cmd_overflow) {
                usb_print_error("command too long");
                g_usb_cmd_overflow = 0U;
                g_usb_cmd_length = 0U;
                continue;
            }

            if(g_usb_cmd_length > 0U) {
                g_usb_cmd_buffer[g_usb_cmd_length] = '\0';
                handle_usb_command(g_usb_cmd_buffer);
                g_usb_cmd_length = 0U;
            }
            continue;
        }

        if(g_usb_cmd_overflow) {
            continue;
        }

        if(g_usb_cmd_length >= (USB_CMD_BUFFER_SIZE - 1U)) {
            g_usb_cmd_overflow = 1U;
            continue;
        }

        g_usb_cmd_buffer[g_usb_cmd_length++] = c;
    }
}

static void can_gpio_config(void)
{
    /* CAN1 shares the filter register block with CAN0, so keep both clocks enabled. */
    rcu_periph_clock_enable(RCU_CAN0);
    rcu_periph_clock_enable(RCU_CAN1);
    rcu_periph_clock_enable(RCU_GPIOB);

    /*
     * CAN1_RX = PB12, CAN1_TX = PB13, AF3.
     * These pins are available on the right-side Arduino header:
     * PB12 is D10 and PB13 is D13 on GD32F503R-START.
     */
    gpio_mode_set(GPIOB, GPIO_MODE_AF, GPIO_PUPD_NONE, GPIO_PIN_12 | GPIO_PIN_13);
    gpio_output_options_set(GPIOB, GPIO_OTYPE_PP, GPIO_OSPEED_LEVEL3, GPIO_PIN_12 | GPIO_PIN_13);
    gpio_af_set(GPIOB, GPIO_AF_3, GPIO_PIN_12 | GPIO_PIN_13);
}

static void can_config(void)
{
    can_parameter_struct can_parameter;

    can_struct_para_init(CAN_INIT_STRUCT, &can_parameter);
    can_deinit(CAN_RX_PERIPH);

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

#if CAN_RX_BAUD == CAN_RX_BAUD_1M
    can_parameter.prescaler = 18U;
#elif CAN_RX_BAUD == CAN_RX_BAUD_500K
    can_parameter.prescaler = 36U;
#else
#error "Unsupported CAN_RX_BAUD"
#endif

    if(ERROR == can_init(CAN_RX_PERIPH, &can_parameter)) {
        g_can_error = 1U;
        led_on(LED1_PIN | LED2_PIN | LED3_PIN);
        while(1) {
        }
    }

    can1_filter_start_bank(14U);

    /* Accept all standard frames into FIFO0. */
    can_filter_mask_mode_init(0x000U, 0x000U, CAN_STANDARD_FIFO0, 14U);
    /* Accept all extended frames into FIFO0. */
    can_filter_mask_mode_init(0x00000000U, 0x00000000U, CAN_EXTENDED_FIFO0, 15U);
}

static void snapshot_message(const can_receive_message_struct *message)
{
    uint8_t i;

    if(CAN_FF_EXTENDED == message->rx_ff) {
        g_last_can_rx.id = message->rx_efid;
        g_last_can_rx.is_extended = 1U;
        led_on(LED3_PIN);
    } else {
        g_last_can_rx.id = message->rx_sfid;
        g_last_can_rx.is_extended = 0U;
        led_off(LED3_PIN);
    }

    g_last_can_rx.is_remote = (CAN_FT_REMOTE == message->rx_ft) ? 1U : 0U;
    g_last_can_rx.length = message->rx_dlen;

    for(i = 0U; i < 8U; i++) {
        g_last_can_rx.data[i] = (i < message->rx_dlen) ? message->rx_data[i] : 0U;
    }

    g_last_can_rx.count++;
}

int main(void)
{
    can_receive_message_struct receive_message;
    uint32_t heartbeat_loops = 0U;

    led_init();
    usb_debug_init();
    usb_debug_puts("GD32F503 CAN1 RX monitor ready, USB CDC, 500K, PB12/PB13\n");
    can_gpio_config();
    can_config();
    can_struct_para_init(CAN_RX_MESSAGE_STRUCT, &receive_message);

    led_on(LED1_PIN);

    while(1) {
        usb_command_poll();

        if(can_receive_message_length_get(CAN_RX_PERIPH, CAN_FIFO0) > 0U) {
            can_message_receive(CAN_RX_PERIPH, CAN_FIFO0, &receive_message);
            snapshot_message(&receive_message);
            usb_print_can_message(&receive_message);
            led_toggle(LED2_PIN);
        }

        heartbeat_loops++;
        if(heartbeat_loops >= USB_HEARTBEAT_LOOPS) {
            heartbeat_loops = 0U;
            usb_debug_puts("USB CDC alive, CAN rx count=");
            usb_debug_put_u32(g_last_can_rx.count);
            usb_debug_puts("\n");
        }

        delay(MAIN_LOOP_DELAY_CYCLES);
    }
}
