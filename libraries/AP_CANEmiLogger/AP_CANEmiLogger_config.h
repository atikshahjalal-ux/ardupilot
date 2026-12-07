#pragma once

#include <AP_HAL/AP_HAL_Boards.h>
#include <AP_Logger/AP_Logger_config.h>

// AP_CANEmiLogger: deterministic ISR-level capture of the bxCAN error-status
// register (TEC/REC/LEC/EWGF/EPVF/BOFF) together with the received frame and a
// sub-microsecond DWT cycle-counter timestamp, for EMI susceptibility research.
//
// Acquisition hooks live in the ChibiOS bxCAN RX and status-change/error
// interrupts (libraries/AP_HAL_ChibiOS/CanIface.cpp). Samples are pushed into a lock-free
// ring buffer (the same ObjectBuffer primitive the bxCAN RX queue itself uses)
// and drained to the onboard log as CEMF/CEMO messages by a dedicated thread,
// so logging can never block CAN reception.
//
// The feature has zero runtime cost (no ring allocation, no thread) unless the
// CAN_EMI_ENABLE parameter is set.

#ifndef HAL_NUM_CAN_IFACES
#define HAL_NUM_CAN_IFACES 0
#endif

#ifndef AP_CAN_EMI_LOGGER_ENABLED
#define AP_CAN_EMI_LOGGER_ENABLED (HAL_NUM_CAN_IFACES > 0) && HAL_LOGGING_ENABLED && \
    !defined(HAL_BUILD_AP_PERIPH) && !defined(HAL_BOOTLOADER_BUILD)
#endif

// Board/test builds may force acquisition on even when old parameter storage
// contains CAN_EMI_ENABLE=0. Keep disabled for every normal board.
#ifndef AP_CAN_EMI_FORCE_ENABLE
#define AP_CAN_EMI_FORCE_ENABLE 0
#endif

// ring buffer holds (1 << AP_CAN_EMI_RING_ORDER) samples of 32 bytes each.
//   order 10 -> 1024 samples -> 32 kB  (~205 ms of buffer at 5000 frames/s)
//   order 11 -> 2048 samples -> 64 kB  (~410 ms of buffer at 5000 frames/s)
// The ring is heap-allocated once at boot when CAN_EMI_ENABLE=1; if the
// allocation fails the feature reports an error and stays disabled.
#ifndef AP_CAN_EMI_RING_ORDER
#if AP_CAN_EMI_FORCE_ENABLE
// The forced CubeBlack lab build has limited heap. Keeping the generic 32 kB
// ring prevented MAVFTP from creating its 2560-byte worker thread. A 16 kB
// ring retains about 102 ms at 5000 frames/s and CEMO exposes any overflow.
#define AP_CAN_EMI_RING_ORDER 9
#else
#define AP_CAN_EMI_RING_ORDER 10
#endif
#endif

// drain thread stack size
#ifndef AP_CAN_EMI_LOGGER_STACK_SIZE
#define AP_CAN_EMI_LOGGER_STACK_SIZE 2048
#endif

// optional GPIO pin number (HAL GPIO numbering) toggled after every captured
// sample for oscilloscope correlation of the exact capture instant.
// -1 disables the marker (default), which leaves the ISR path minimal.
#ifndef AP_CAN_EMI_SYNC_PIN
#define AP_CAN_EMI_SYNC_PIN -1
#endif
