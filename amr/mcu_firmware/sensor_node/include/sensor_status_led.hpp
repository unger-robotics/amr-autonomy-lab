/**
 * @file sensor_status_led.hpp
 * @brief SIA-05 zeigt ausbleibenden Fortschritt von Core 1 an der internen LED an.
 */
#pragma once
#include <Arduino.h>
#include "config_sensors.h"
#include "core_watchdog.hpp"

namespace amr::sensors {
/// @brief Gib der Watchdog-Warnung Vorrang vor dem normalen Blinken.
class SensorStatusLed {
    static constexpr uint32_t toggle_interval = 21; ///< Schleifendurchläufe je Pegelwechsel.
    control::CoreWatchdog watchdog_{timing::watchdog_miss_limit};
    uint32_t loop_count_ = 0;
    bool blink_on_ = false;

  public:
    /**
     * @brief Aktualisiere die aktive Low-LED einmal pro Durchlauf auf Core 0.
     * @param[in] heartbeat Atomar gelesener Fortschrittszähler von Core 1.
     */
    void update(uint32_t heartbeat) {
        if (watchdog_.observe(heartbeat)) {
            digitalWrite(hal::pin_led_internal, LOW);
            return;
        }
        if (++loop_count_ >= toggle_interval) {
            loop_count_ = 0;
            blink_on_ = !blink_on_;
            digitalWrite(hal::pin_led_internal, blink_on_ ? LOW : HIGH);
        }
    }
};
} // namespace amr::sensors
