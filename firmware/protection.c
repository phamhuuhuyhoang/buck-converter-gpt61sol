#include "protection.h"

struct outputs supervisor_tick(struct supervisor *s, bool permit, bool latch_n,
                               bool above_uv, bool above_ready)
{
    const struct outputs off = {false, false, false, 0};
    if (!latch_n || s->mode == LATCHED) {
        s->mode = LATCHED;
        return (struct outputs){false, true, false, 0};
    }

    if (s->mode == RETRY_WAIT) {
        if (s->elapsed < RETRY_DELAY_MS) {
            ++s->elapsed;
        }
        if (s->elapsed == RETRY_DELAY_MS) {
            s->mode = WAIT_INPUT;
            s->input_good = 0;
        }
        return off;
    }

    if (!permit) {
        s->mode = WAIT_INPUT;
        s->input_good = 0;
        s->uv_samples = 0;
        s->healthy_samples = 0;
        return off;
    }

    switch (s->mode) {
    case WAIT_INPUT:
        if (++s->input_good < START_QUALIFY_MS)
            return off;
        s->mode = RAMP;
        s->elapsed = 0;
        return (struct outputs){true, false, false, 0};

    case RAMP:
        if (++s->elapsed == RAMP_MS) {
            s->mode = ARM;
            s->elapsed = 0;
            return (struct outputs){true, false, false, 800};
        }
        return (struct outputs){true, false, false, (uint16_t)(8u*s->elapsed)};

    case ARM:
        if (++s->elapsed == ARM_MS) {
            s->mode = MONITOR;
            s->uv_samples = 0;
            s->healthy_samples = 0;
        }
        return (struct outputs){true, false, false, 815};

    case MONITOR:
        s->uv_samples = above_uv ? 0 : (uint16_t)(s->uv_samples + 1u);
        if (s->uv_samples >= UV_DEBOUNCE_MS) {
            if (s->retries == MAX_RETRIES) {
                s->mode = LATCHED;
                return (struct outputs){false, true, false, 0};
            }
            ++s->retries;
            s->mode = RETRY_WAIT;
            s->elapsed = 0;
            return off;
        }
        if (!above_ready)
            s->healthy_samples = 0;
        else if (s->healthy_samples < RECOVERY_MS)
            ++s->healthy_samples;
        if (s->healthy_samples == RECOVERY_MS)
            s->retries = 0;
        return (struct outputs){true, false, s->healthy_samples >= ARM_MS, 815};

    default:
        s->mode = LATCHED;
        return (struct outputs){false, true, false, 0};
    }
}

bool output_above(uint16_t reading, uint16_t vref_reading, uint32_t threshold_mv)
{
    return (uint32_t)reading * (2500u * 54u) >= (uint32_t)vref_reading * threshold_mv * 15u;
}

uint16_t pwm_compare(uint16_t ref, uint16_t track_mv)
{
    /* round(ref * Vtrack * 512 * 13.32 / (2500 * 4095 * 3.32)). */
    uint32_t product = (uint32_t)ref * track_mv;
    uint32_t level = (product * 842u + (1u << 21)) >> 22;
    return (uint16_t)(level > 512u ? 512u : level);
}
