/* Generate the protection stimulus from the production state machine. */
#include <stdbool.h>
#include <stdio.h>
#include "../firmware/protection.h"

static int adc(int input_mv, unsigned numerator, unsigned denominator)
{
    return (int)((4095u * (unsigned)input_mv * numerator + 1650u * denominator)
        / (3300u * denominator));
}

int main(void)
{
    struct supervisor state = {0};
    bool latch_n = true;
    const int ref = adc(2500, 1, 1);
    puts("ms,permit,por,reset,adc_mv,run,latch_n,pwm,load_ready");
    for (int ms = 0; ms <= 5000; ++ms) {
        const bool por = (ms >= 20 && ms < 4650) || ms >= 4750;
        const bool reset = ms == 4240;
        const bool permit = por && (ms < 160 || ms >= 175);
        const int stimulus_mv = ms >= 380 && ms < 4250 ? 4000 : 6250;
        const int sample = adc(stimulus_mv, 15, 54);
        if (!por || reset)
            state = (struct supervisor){0};
        if (!por)
            latch_n = true;
        struct outputs command = supervisor_tick(&state, permit, latch_n,
            output_above(sample, ref, OUTPUT_UV_MV), output_above(sample, ref, OUTPUT_READY_MV));
        if (por && command.latch)
            latch_n = false;
        printf("%d,%d,%d,%d,%d,%d,%d,%u,%d\n", ms,permit,por,reset,stimulus_mv,
            command.run && latch_n,latch_n,pwm_compare(ref,command.track_mv),command.load_ready);
    }
}
