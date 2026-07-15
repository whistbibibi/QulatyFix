#include "gd32f50x.h"

uint32_t SystemCoreClock = IRC8M_VALUE;

void SystemInit(void)
{
#if (__FPU_PRESENT == 1) && (__FPU_USED == 1U)
    SCB->CPACR |= ((3UL << 10 * 2) | (3UL << 11 * 2));
#endif

    RCU_CTL |= RCU_CTL_IRC8MEN;
    while(0U == (RCU_CTL & RCU_CTL_IRC8MSTB)) {
    }

    RCU_CFG0 &= ~RCU_CFG0_SCS;
    RCU_CFG0 |= RCU_CKSYSSRC_IRC8M;
    while(RCU_CKSYSSRC_IRC8M != (RCU_CFG0 & RCU_CFG0_SCSS)) {
    }

    RCU_CFG0 &= ~(RCU_CFG0_AHBPSC | RCU_CFG0_APB1PSC | RCU_CFG0_APB2PSC);
    RCU_CFG0 |= (RCU_AHB_CKSYS_DIV1 | RCU_APB1_CKAHB_DIV1 | RCU_APB2_CKAHB_DIV1);

    RCU_CTL &= ~(RCU_CTL_HXTALEN | RCU_CTL_PLL0EN | RCU_CTL_PLL1EN);
    RCU_INT = 0x01BF0000U;
    RCU_ADDINT = 0x00400000U;

    nvic_vector_table_set(NVIC_VECTTAB_FLASH, 0x00U);
    SystemCoreClock = IRC8M_VALUE;
}

void SystemCoreClockUpdate(void)
{
    SystemCoreClock = IRC8M_VALUE;
}
