/*
  Deterministic CAN EMI acquisition and logging.

  The acquisition hook is in the ChibiOS bxCAN driver RX interrupt
  (AP_HAL_ChibiOS/CanIface.cpp): per received frame it reads the DWT cycle
  counter and CAN->ESR exactly once, before the driver clears ESR, and pushes a
  CanEmiSample into the lock-free ring below. This thread drains the ring into
  the onboard log as CEMF records and emits a 1 Hz CEMO overflow/statistics
  record. Because the ISR half and the persistence half are decoupled, a slow
  or missing SD card can never block CAN reception; any resulting loss is
  counted in CEMO.Dropped.
 */

#include "AP_CANEmiLogger.h"

#if AP_CAN_EMI_LOGGER_ENABLED

#include <AP_HAL/AP_HAL.h>
#include <AP_Logger/AP_Logger.h>
#include <GCS_MAVLink/GCS.h>
#include <cstring>

#include "LogStructure.h"

extern const AP_HAL::HAL& hal;

// table of user settable parameters, registered via AP_CANManager ("CAN_EMI_*")
const AP_Param::GroupInfo AP_CANEmiLogger::var_info[] = {

    // @Param: ENABLE
    // @DisplayName: CAN EMI logger enable
    // @Description: Enables ISR-level capture of the bxCAN error-status register (TEC/REC/LEC/EWGF/EPVF/BOFF) per received CAN frame, logged as CEMF messages with a 1 Hz CEMO overflow record. Research instrumentation for EMI susceptibility experiments; reception is never blocked by logging and any loss is counted in CEMO.Dropped. allocates a (1 << AP_CAN_EMI_RING_ORDER) * 32 byte ring buffer when enabled.
    // @Values: 0:Disabled,1:Enabled
    // @User: Advanced
    // @RebootRequired: True
    AP_GROUPINFO_FLAGS("ENABLE", 0, AP_CANEmiLogger, _param_enable, 0, AP_PARAM_FLAG_ENABLE),

    AP_GROUPEND
};

AP_CANEmiLogger *AP_CANEmiLogger::_singleton;

AP_CANEmiLogger::AP_CANEmiLogger()
{
    AP_Param::setup_object_defaults(this, var_info);
    if (_singleton != nullptr) {
        AP_HAL::panic("AP_CANEmiLogger must be singleton");
    }
    _singleton = this;
}

void AP_CANEmiLogger::init()
{
    if ((!_param_enable && !AP_CAN_EMI_FORCE_ENABLE) || _thread_started) {
        return;
    }

#if AP_CAN_EMI_FORCE_ENABLE
    // The dedicated lab image must create SD records while sitting safely
    // disarmed even if old parameter storage overrides LOG_DISARMED.
    AP::logger().set_force_log_disarmed(true);
#endif

    // Heap-allocate the ring only when enabled so the feature has zero RAM
    // cost when off. ObjectBuffer allocates (RING_SIZE + 1) samples.
    _ring = NEW_NOTHROW ObjectBuffer<CanEmiSample>(RING_SIZE);
    if (_ring == nullptr || _ring->get_size() == 0) {
        GCS_SEND_TEXT(MAV_SEVERITY_ERROR, "CANEMI: ring alloc failed (%u bytes)",
                      (unsigned)((RING_SIZE + 1) * sizeof(CanEmiSample)));
        return;
    }

    // optional oscilloscope correlation marker
#if AP_CAN_EMI_SYNC_PIN >= 0
    hal.gpio->pinMode(AP_CAN_EMI_SYNC_PIN, HAL_GPIO_OUTPUT);
    hal.gpio->write(AP_CAN_EMI_SYNC_PIN, 0);
#endif

    // PRIORITY_IO + 2 resolves to ChibiOS priority 60: above IO (58) and
    // storage (59) so draining stays responsive, but far below the CAN driver
    // (178) and the timer/rcout (181) threads.
    if (!hal.scheduler->thread_create(FUNCTOR_BIND_MEMBER(&AP_CANEmiLogger::logger_thread, void),
                                      "can_emi",
                                      AP_CAN_EMI_LOGGER_STACK_SIZE,
                                      AP_HAL::Scheduler::PRIORITY_IO, 2)) {
        GCS_SEND_TEXT(MAV_SEVERITY_ERROR, "CANEMI: thread create failed");
        return;
    }
    _thread_started = true;

    // publish last: the ISR gates on this, so a half-initialised ring can
    // never be observed by the producer
    _enabled = true;

    GCS_SEND_TEXT(MAV_SEVERITY_INFO, "CANEMI: logging %u-sample ring%s",
                  (unsigned)RING_SIZE, AP_CAN_EMI_FORCE_ENABLE ? " (forced)" : "");
}

void AP_CANEmiLogger::pulse_sync()
{
#if AP_CAN_EMI_SYNC_PIN >= 0
    hal.gpio->toggle(AP_CAN_EMI_SYNC_PIN);
#endif
}

/*
  Drain every sample the ring currently holds into the onboard log. A sample
  is only popped after the logger accepts it; when the logger buffer is full
  the sample stays in the ring and is retried on the next pass, so an SD stall
  backs samples up in the ring instead of silently discarding them.
 */
uint32_t AP_CANEmiLogger::drain_ring()
{
    ObjectBuffer<CanEmiSample> *ring = _ring;
    if (ring == nullptr) {
        return 0;
    }

    // track worst-case occupancy; the ISR never touches this
    const uint32_t occupancy = ring->available();
    if (occupancy > _highwater) {
        _highwater = occupancy;
    }

    uint32_t n = 0;
    CanEmiSample s;
    while (ring->peek(s)) {
        // pack the payload into two little-endian uint32 fields (D0 = B0..B3)
        uint32_t data0, data1;
        memcpy(&data0, &s.data[0], sizeof(data0));
        memcpy(&data1, &s.data[4], sizeof(data1));
        const struct log_CEMF pkt {
            LOG_PACKET_HEADER_INIT(LOG_CEMF_MSG),
            time_us : s.time_us,
            t_cycles : s.t_cycles,
            id : s.id,
            bus : s.bus,
            dlc : s.dlc,
            tec : s.tec,
            rec : s.rec,
            lec : s.lec,
            flags : s.flags,
            data0 : data0,
            data1 : data1,
        };
        // WriteBlock_first_succeed returns false when the file backend buffer
        // is full, so a busy SD card stops the drain here and the sample stays
        // queued in the ring to be retried on the next pass
        if (!AP::logger().WriteBlock_first_succeed(&pkt, sizeof(pkt))) {
            break;
        }
        ring->pop();
        _last_tec = s.tec;
        _last_rec = s.rec;
        _last_lec = s.lec;
        _last_flags = s.flags;
        n++;
    }
    _drained_since_stats += n;
    return n;
}

void AP_CANEmiLogger::write_stats()
{
    const struct log_CEMO pkt {
        LOG_PACKET_HEADER_INIT(LOG_CEMO_MSG),
        time_us : AP_HAL::micros64(),
        dropped : _overflow,
        highwater : _highwater,
        backlog : _drained_since_stats,
        tec : _last_tec,
        rec : _last_rec,
        lec : _last_lec,
        flags : _last_flags,
    };
    _drained_since_stats = 0;
    AP::logger().WriteBlock(&pkt, sizeof(pkt));
}

void AP_CANEmiLogger::logger_thread()
{
    for (;;) {
        drain_ring();

        const uint32_t now_ms = AP_HAL::millis();
        if (now_ms - _last_stats_ms >= 1000) {
            _last_stats_ms = now_ms;
            write_stats();
        }

        // 1 ms cadence: at 5000 frames/s only ~5 frames accumulate per pass,
        // and the sleep guarantees the lower-priority logger IO thread plenty
        // of CPU to flush to the SD card
        hal.scheduler->delay_microseconds(1000);
    }
}

#endif // AP_CAN_EMI_LOGGER_ENABLED
