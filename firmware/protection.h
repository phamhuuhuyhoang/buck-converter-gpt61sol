#ifndef LTC3890_PROTECTION_H
#define LTC3890_PROTECTION_H

#include <stdbool.h>
#include <stdint.h>

enum mode { WAIT_INPUT, RAMP, ARM, MONITOR, RETRY_WAIT, LATCHED };
enum {
    RAMP_MS = 100,
    START_QUALIFY_MS = 5,
    ARM_MS = 20,
    UV_DEBOUNCE_MS = 10,
    RECOVERY_MS = 1000,
    RETRY_DELAY_MS = 1000,
    MAX_RETRIES = 3,
    OUTPUT_UV_MV = 4375,
    OUTPUT_READY_MV = 6125
};

struct supervisor {
    enum mode mode;
    uint16_t elapsed, input_good, uv_samples, healthy_samples;
    uint8_t retries;
};

struct outputs {
    bool run, latch, load_ready;
    uint16_t track_mv;
};

struct outputs supervisor_tick(struct supervisor *state, bool permit, bool latch_n,
                               bool above_uv, bool above_ready);
bool output_above(uint16_t reading, uint16_t vref_reading, uint32_t threshold_mv);
uint16_t pwm_compare(uint16_t vref_reading, uint16_t track_mv);

#endif
