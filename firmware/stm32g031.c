#include "protection.h"

#define REG(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define BIT(n) (1u << (n))
#define RCC_IOPENR REG(0x40021034)
#define RCC_APBENR1 REG(0x4002103c)
#define RCC_APBENR2 REG(0x40021040)
#define GPIO_MODE REG(0x50000000)
#define GPIO_IDR REG(0x50000010)
#define GPIO_BSRR REG(0x50000018)
#define GPIO_AFRL REG(0x50000020)
#define GPIOB_MODE REG(0x50000400)
#define GPIOB_IDR REG(0x50000410)
#define ADC_ISR REG(0x40012400)
#define ADC_CR REG(0x40012408)
#define ADC_CFGR1 REG(0x4001240c)
#define ADC_CFGR2 REG(0x40012410)
#define ADC_SMPR REG(0x40012414)
#define ADC_CHSELR REG(0x40012428)
#define ADC_DR REG(0x40012440)
#define ADC_CALFACT REG(0x400124b4)
#define TIM3_CR1 REG(0x40000400)
#define TIM3_EGR REG(0x40000414)
#define TIM3_CCMR1 REG(0x40000418)
#define TIM3_CCER REG(0x40000420)
#define TIM3_PSC REG(0x40000428)
#define TIM3_ARR REG(0x4000042c)
#define TIM3_CCR1 REG(0x40000434)
#define SYST_CSR REG(0xe000e010)
#define SYST_RVR REG(0xe000e014)
#define SYST_CVR REG(0xe000e018)
#define IWDG_KR REG(0x40003000)
#define IWDG_PR REG(0x40003004)
#define IWDG_RLR REG(0x40003008)
#define IWDG_SR REG(0x4000300c)

enum { PIN_PERMIT = 2, PIN_LATCH_N = 3, PIN_RUN = 4, PIN_SET = 5, PIN_READY = 7 };

static void fail_off(void)
{
    GPIO_BSRR = (BIT(PIN_RUN) | BIT(PIN_READY) | BIT(PIN_SET)) << 16;
    TIM3_CCR1 = 0;
    for (;;) { }
}

static void wait_flag(volatile uint32_t *reg, uint32_t mask, bool set)
{
    for (uint32_t timeout = 160000; timeout; --timeout)
        if (((*reg & mask) != 0u) == set)
            return;
    fail_off();
}

static uint16_t sample(unsigned channel)
{
    ADC_CHSELR = BIT(channel);
    wait_flag(&ADC_ISR, BIT(13), true);   /* CCRDY */
    ADC_ISR = BIT(13);
    ADC_CR |= BIT(2);                    /* ADSTART */
    wait_flag(&ADC_ISR, BIT(2), true);    /* EOC */
    return (uint16_t)ADC_DR;
}

int protection_main(void)
{
    RCC_IOPENR |= BIT(0) | BIT(1);
    RCC_APBENR1 |= BIT(1);                /* TIM3 */
    RCC_APBENR2 |= BIT(20);               /* ADC */
    (void)RCC_APBENR2;

    GPIO_BSRR = (BIT(PIN_RUN) | BIT(PIN_READY) | BIT(PIN_SET)) << 16;
    GPIO_AFRL = (GPIO_AFRL & ~(15u << 24)) | (1u << 24); /* PA6 AF1 = TIM3_CH1 */
    GPIO_MODE = (GPIO_MODE & ~0xffffu) | 0x650fu;       /* Analog A0/A1, input A2/A3 */
    GPIOB_MODE &= ~3u;                                  /* PB0 reads the external POR */

    TIM3_PSC = 0;
    TIM3_ARR = 511;                       /* 16 MHz / 512 = 31.25 kHz */
    TIM3_CCMR1 = (6u << 4) | BIT(3);      /* PWM1 and preloaded compare */
    TIM3_CCR1 = 0;
    TIM3_CCER = BIT(0);
    TIM3_EGR = BIT(0);
    TIM3_CR1 = BIT(7) | BIT(0);

    ADC_CFGR1 = 0;
    ADC_CFGR2 = BIT(30);                  /* synchronous PCLK / 2 */
    ADC_SMPR = 7u;                        /* 160.5 ADC cycles */
    ADC_CR = BIT(28);                     /* ADVREGEN */
    for (volatile unsigned i = 0; i < 400; ++i) { }
    unsigned calibration = 0;
    for (unsigned i = 0; i < 8; ++i) {
        ADC_CR |= BIT(31);
        wait_flag(&ADC_CR, BIT(31), false);
        unsigned factor = (unsigned)ADC_DR & 0x7fu;
        calibration += factor + 1u;
    }
    calibration = (calibration + 7u) / 8u;
    ADC_CALFACT = calibration > 0x7fu ? 0x7fu : calibration;
    ADC_ISR = BIT(0);
    ADC_CR |= BIT(0);
    wait_flag(&ADC_ISR, BIT(0), true);

    SYST_RVR = 15999u;                    /* 1 ms at reset HSI16 clock */
    SYST_CVR = 0;
    SYST_CSR = BIT(2) | BIT(0);           /* system clock, poll COUNTFLAG */

    IWDG_KR = 0xccccu;
    IWDG_KR = 0x5555u;
    IWDG_PR = 3u;                         /* /32, nominal 160 ms with LSI */
    IWDG_RLR = 159u;
    wait_flag(&IWDG_SR, 3u, false);
    IWDG_KR = 0xaaaau;

    struct supervisor state = {WAIT_INPUT, 0, 0, 0, 0, 0};
    for (;;) {
        while ((SYST_CSR & BIT(16)) == 0u) { }
        uint16_t ref = sample(1);
        uint16_t out = sample(0);
        unsigned inputs = GPIO_IDR;
        bool adc_valid = ref > 2820u && ref < 3450u;
        bool por_released = (GPIOB_IDR & BIT(0)) != 0u;
        /* External POR can assert while the MCU still has sufficient supply to run. */
        if (!por_released)
            state = (struct supervisor){0};
        bool latch_n = !por_released || (inputs & BIT(PIN_LATCH_N)) != 0u;
        bool permit = por_released && adc_valid && (inputs & BIT(PIN_PERMIT)) != 0u;
        struct outputs next = supervisor_tick(&state, permit, latch_n,
            adc_valid && output_above(out, ref, OUTPUT_UV_MV),
            adc_valid && output_above(out, ref, OUTPUT_READY_MV));
        uint32_t high = (next.run ? BIT(PIN_RUN) : 0u) |
                        (next.latch ? BIT(PIN_SET) : 0u) |
                        (next.load_ready ? BIT(PIN_READY) : 0u);
        TIM3_CCR1 = pwm_compare(ref, next.track_mv);
        uint32_t outputs = BIT(PIN_RUN) | BIT(PIN_READY) | BIT(PIN_SET);
        GPIO_BSRR = high | ((outputs & ~high) << 16);
        IWDG_KR = 0xaaaau;
    }
}
