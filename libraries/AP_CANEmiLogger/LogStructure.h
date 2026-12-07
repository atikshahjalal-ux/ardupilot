#pragma once
/*
  log structures for AP_CANEmiLogger
 */

#include <AP_Logger/LogStructure.h>
#include "AP_CANEmiLogger_config.h"

// message ids are always reserved so the LogMessages enum stays stable
// regardless of whether the feature is compiled in
#define LOG_IDS_FROM_CANEMI \
    LOG_CEMF_MSG,           \
    LOG_CEMO_MSG

#if AP_CAN_EMI_LOGGER_ENABLED

// @LoggerMessage: CEMF
// @Description: Per-frame CAN EMI capture from the bxCAN RX ISR: the received
//   frame together with the error-status register (TEC/REC/LEC and the
//   EWGF/EPVF/BOFF flags) sampled before the driver clears ESR, and a DWT
//   cycle-counter timestamp for sub-microsecond resolution. TCyc wraps every
//   2^32 cycles (~25.6 s at 168 MHz); unwrap it against TimeUS offline.
// @Field: TimeUS: Time since system startup (microseconds)
// @Field: TCyc: DWT cycle counter at capture (cycles at the CPU clock)
// @Field: Id: frame identifier (11 or 29 bit, see Flags bit 3)
// @Field: Bus: bus number (0 = CAN1)
// @Field: DLC: data length code
// @Field: TEC: transmit error counter
// @Field: REC: receive error counter
// @Field: LEC: last error code (0 none, 1 stuff, 2 form, 3 ACK, 4 bit recessive, 5 bit dominant, 6 CRC)
// @Field: Flags: bit0 EWGF, bit1 EPVF, bit2 BOFF, bit3 IDE, bit4 RTR, bit5 FIFO1, bit6 asynchronous error event (no associated frame)
// @Field: D0: payload bytes 0-3 (little-endian, split into B0..B3 offline)
// @Field: D1: payload bytes 4-7 (little-endian, split into B4..B7 offline)
struct PACKED log_CEMF {
    LOG_PACKET_HEADER;
    uint64_t time_us;
    uint32_t t_cycles;
    uint32_t id;
    uint8_t bus;
    uint8_t dlc;
    uint8_t tec;
    uint8_t rec;
    uint8_t lec;
    uint8_t flags;
    uint32_t data0;
    uint32_t data1;
};

// @LoggerMessage: CEMO
// @Description: 1 Hz CAN EMI logger overflow/statistics record. Dropped == 0
//   over a run is the machine-checkable proof that no frame was lost.
// @Field: TimeUS: Time since system startup (microseconds)
// @Field: Dropped: cumulative samples dropped because the ring was full
// @Field: Highwater: maximum ring occupancy observed (samples)
// @Field: Backlog: samples drained to the log in the last second
// @Field: TEC: transmit error counter of the most recent frame
// @Field: REC: receive error counter of the most recent frame
// @Field: LEC: last error code of the most recent frame
// @Field: Flags: flag bits of the most recent frame (see CEMF)
struct PACKED log_CEMO {
    LOG_PACKET_HEADER;
    uint64_t time_us;
    uint32_t dropped;
    uint32_t highwater;
    uint32_t backlog;
    uint8_t tec;
    uint8_t rec;
    uint8_t lec;
    uint8_t flags;
};

#define LOG_STRUCTURE_FROM_CANEMI \
    { LOG_CEMF_MSG, sizeof(log_CEMF), \
      "CEMF", "QIIBBBBBBII", "TimeUS,TCyc,Id,Bus,DLC,TEC,REC,LEC,Flags,D0,D1", "s--#-------", "F----------", false }, \
    { LOG_CEMO_MSG, sizeof(log_CEMO), \
      "CEMO", "QIIIBBBB", "TimeUS,Dropped,Highwater,Backlog,TEC,REC,LEC,Flags", "s-------", "F-------", false },

#else
#define LOG_STRUCTURE_FROM_CANEMI
#endif // AP_CAN_EMI_LOGGER_ENABLED
