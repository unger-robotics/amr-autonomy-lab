/**
 * @file motor_pwm.hpp
 * @brief SIA-07 begrenzt die Stellgröße pro Rad vor der Ganzzahlwandlung.
 */
#pragma once
#include "config_drive.h"
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace amr::control {
/**
 * @brief Berechne den signierten PID-Meldewert für 0x220 vor der Totzone.
 * @param[in] control_ratio Normierter Reglerausgang im Bereich von −1 bis +1.
 * @return Auf ±255 begrenzter Wert in PWM-Schritten, bei ungültiger Zahl null.
 */
inline int16_t pid_output_counts(float control_ratio) {
    if (!std::isfinite(control_ratio))
        return 0;
    return static_cast<int16_t>(std::clamp(control_ratio, -1.0F, 1.0F) * pwm::motor_max);
}

/**
 * @brief Wende Totzone und Anlaufschwelle für die Endstufe an.
 * @param[in] control_ratio Normierter Reglerausgang, Vorzeichen gibt die Richtung vor.
 * @return Null bei ungültigem Wert oder Betrag unter 0,08, sonst ±35 bis ±255 Schritte.
 */
inline int16_t motor_pwm_counts(float control_ratio) {
    if (!std::isfinite(control_ratio) || std::fabs(control_ratio) < pid::deadband_threshold)
        return 0;
    const auto magnitude_counts =
        std::max(pid_output_counts(std::fabs(control_ratio)), static_cast<int16_t>(pwm::deadzone));
    return control_ratio < 0 ? -magnitude_counts : magnitude_counts;
}
} // namespace amr::control
