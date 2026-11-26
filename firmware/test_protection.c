#include <assert.h>
#include <stdio.h>
#include "protection.h"

static void start(struct supervisor *s)
{
    struct outputs o;
    for (int i=1; i<START_QUALIFY_MS; ++i)
        assert(!supervisor_tick(s,true,true,false,false).run);
    o=supervisor_tick(s,true,true,false,false);
    assert(o.run && !o.track_mv && !o.load_ready);
    for (int i=1; i<=RAMP_MS; ++i) {
        o=supervisor_tick(s,true,true,false,false);
        assert(o.run && !o.load_ready && o.track_mv==8*i);
    }
    for (int i=0; i<ARM_MS; ++i)
        assert(supervisor_tick(s,true,true,false,false).run);
}

int main(void)
{
    struct supervisor s={0};
    assert(!supervisor_tick(&s,false,true,false,false).run);
    for (int i=0;i<=MAX_RETRIES;++i) {
        start(&s);
        for (int k=1;k<UV_DEBOUNCE_MS;++k)
            assert(supervisor_tick(&s,true,true,false,false).run);
        struct outputs o=supervisor_tick(&s,true,true,false,false);
        assert(!o.run);
        if (i==MAX_RETRIES) {
            assert(o.latch && s.mode==LATCHED);
            break;
        }
        assert(!o.latch && s.retries==i+1);
        for (int k=0;k<RETRY_DELAY_MS;++k)
            assert(!supervisor_tick(&s,true,true,false,false).run);
    }
    assert(supervisor_tick(&s,true,true,true,true).latch);
    s=(struct supervisor){0};
    assert(supervisor_tick(&s,true,false,true,true).latch);
    s=(struct supervisor){0};
    start(&s);
    for(int i=0;i<ARM_MS;++i)
        assert(supervisor_tick(&s,true,true,true,true).load_ready==(i+1==ARM_MS));
    assert(!supervisor_tick(&s,false,true,true,true).run);
    assert(s.mode==WAIT_INPUT);
    assert(s.retries==0);
    start(&s); /* A new input-valid interval uses the full ramp. */
    for (int k=0;k<UV_DEBOUNCE_MS;++k)
        (void)supervisor_tick(&s,true,true,false,false);
    assert(s.retries==1 && s.mode==RETRY_WAIT);
    for (int k=0;k<RETRY_DELAY_MS;++k)
        assert(!supervisor_tick(&s,true,true,false,false).run);
    start(&s);
    for (int k=0;k<RECOVERY_MS;++k)
        assert(supervisor_tick(&s,true,true,true,true).run);
    assert(s.retries==0);
    assert(!output_above(1507,3102,4375));
    assert(output_above(1509,3102,4375));
    assert(pwm_compare(3102,800)>=498 && pwm_compare(3102,800)<=500);
    assert(pwm_compare(3102,0)==0);
    puts("PASS: 100 ms initial/reset ramps, UV blanking/debounce, three retries, latch and hardware permit");
}
