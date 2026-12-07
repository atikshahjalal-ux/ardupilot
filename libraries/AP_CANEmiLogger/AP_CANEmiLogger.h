#pragma once

#include "AP_CANEmiLogger_config.h"

#if AP_CAN_EMI_LOGGER_ENABLED

#include <AP_Common/AP_Common.h>
#include <AP_Param/AP_Param.h>
#include <AP_HAL/utility/RingBuffer.h>

// flag bits in CanEmiSample.flags and the CEMF/CEMO Flags field
#define CAN_EMI_FLAG_EWGF  0x01   // bxCAN ESR.EWGF: error warning (TEC or REC >= 96)
#define CAN_EMI_FLAG_EPVF  0x02   // bxCAN ESR.EPVF: error passive (TEC or REC >= 128)
#define CAN_EMI_FLAG_BOFF  0x04   // bxCAN ESR.BOFF: bus-off
#define CAN_EMI_FLAG_IDE   0x08   // frame has an extended (29-bit) identifier
#define CAN_EMI_FLAG_RTR   0x10   // frame is a remote transmission request
#define CAN_EMI_FLAG_FIFO1 0x20   // frame was received in RX FIFO 1 (else FIFO 0)
#define CAN_EMI_FLAG_ERROR 0x40   // asynchronous bxCAN error/status event; no frame

/*
  One captured CAN frame plus the bxCAN error-status snapshot, produced in the
  RX interrupt before the driver clears ESR. Field order is chosen so the
  struct needs no tail padding (30 bytes of data, 32 with 8-byte alignment);
  keep it naturally aligned so the ISR push is a handful of word copies.
 */
struct CanEmiSample {
    uint64_t time_us;    // coarse ArduPilot monotonic timestamp (AP_HAL::micros64)
    uint32_t t_cycles;   // DWT cycle counter at capture (sub-microsecond resolution)
    uint32_t id;         // CAN identifier (11 or 29 bit, see CAN_EMI_FLAG_IDE)
    uint8_t  data[8];    // payload, for PRBS31 bit-error verification
    uint8_t  bus;        // HAL CAN interface index (0 = CAN1)
    uint8_t  dlc;        // data length code
    uint8_t  tec;        // bxCAN ESR[23:16] transmit error counter
    uint8_t  rec;        // bxCAN ESR[31:24] receive error counter
    uint8_t  lec;        // bxCAN ESR[6:4] last error code
    uint8_t  flags;      // CAN_EMI_FLAG_* bitmask
};
static_assert(sizeof(CanEmiSample) == 32, "CanEmiSample must stay 32 bytes");

class AP_CANEmiLogger
{
public:
    AP_CANEmiLogger();

    /* Do not allow copies */
    CLASS_NO_COPY(AP_CANEmiLogger);

    static AP_CANEmiLogger *get_singleton() { return _singleton; }

    static const struct AP_Param::GroupInfo var_info[];

    // Allocate the ring and start the drain thread. Called from
    // AP_CANManager::init() before the CAN interfaces are brought up. Does
    // nothing unless the CAN_EMI_ENABLE parameter is set.
    void init();

    // true when the ISR may push samples (parameter set and ring allocated)
    bool enabled() const { return _enabled; }

    /*
      ISR producer. Never blocks, never takes a lock, never allocates; on a
      full ring the newest sample is dropped and counted in the CEMO record.
      ObjectBuffer is the same lock-free primitive the bxCAN RX queue itself
      uses in this interrupt, with std::atomic head/tail providing the
      data-before-publish ordering.
     */
    void push_sample(const CanEmiSample &sample)
    {
        ObjectBuffer<CanEmiSample> *ring = _ring;
        if (ring != nullptr && ring->push(sample)) {
            return;
        }
        _overflow++;
    }

    // optional oscilloscope marker toggled per captured sample. Compiled to
    // nothing unless AP_CAN_EMI_SYNC_PIN is set to a HAL GPIO number.
    void pulse_sync();

private:
    void logger_thread();
    uint32_t drain_ring();      // consumer side; returns samples written
    void write_stats();         // 1 Hz CEMO record

    static constexpr uint32_t RING_SIZE = (1u << AP_CAN_EMI_RING_ORDER);

    static AP_CANEmiLogger *_singleton;

    AP_Int8 _param_enable;      // CAN_EMI_ENABLE

    ObjectBuffer<CanEmiSample> *_ring;  // heap-allocated in init() when enabled

    // written by the ISR producer only
    volatile uint32_t _overflow;    // samples dropped because the ring was full

    // written by the drain thread only
    volatile bool _enabled;         // published last in init(); gates the ISR
    uint32_t _highwater;            // max ring occupancy observed (1 ms resolution)
    uint32_t _last_stats_ms;
    uint32_t _drained_since_stats;
    uint8_t _last_tec;              // ESR fields of the most recently drained sample
    uint8_t _last_rec;
    uint8_t _last_lec;
    uint8_t _last_flags;
    bool _thread_started;
};

#endif // AP_CAN_EMI_LOGGER_ENABLED
