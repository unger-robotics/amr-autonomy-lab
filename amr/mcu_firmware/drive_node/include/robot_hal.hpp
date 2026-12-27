/**
 * @file robot_hal.hpp
 * @brief Verbinde Encoder und Motorsteller mit den Anschlüssen des Fahrknotens.
 */
#pragma once
#include <Arduino.h>
#include "motor_pwm.hpp"
#include "config_drive.h"

volatile int32_t encoder_left_count = 0;  ///< Vorzeichenbehaftete Schritte links.
volatile int32_t encoder_right_count = 0; ///< Vorzeichenbehaftete Schritte rechts.

// Overflow-Analyse: int32_t max ~2.147 Mrd Ticks
// Bei 2x-Quadratur (0,273 mm/Tick) entspricht dies ~586 km Gesamtfahrstrecke

/// @brief Zähle die linke Encoderflanke abhängig von der Drehrichtung.
void IRAM_ATTR isr_enc_left() {
    if (digitalRead(amr::hal::pin_enc_left_a) ^ digitalRead(amr::hal::pin_enc_left_b)) {
        encoder_left_count--;
    } else {
        encoder_left_count++;
    }
}

/// @brief Zähle die rechte Encoderflanke mit spiegelverkehrtem Einbau.
void IRAM_ATTR isr_enc_right() {
    if (digitalRead(amr::hal::pin_enc_right_a) ^ digitalRead(amr::hal::pin_enc_right_b)) {
        encoder_right_count++;
    } else {
        encoder_right_count--;
    }
}

namespace amr::hardware {

/// @brief Kapsle die Ein- und Ausgänge des Fahrknotens.
class RobotHAL {
  private:
    portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;

    /**
     * @brief Schreibe die nach SIA-07 begrenzte Stellgröße auf ein Richtungspaar.
     * @param[in] forward_channel PWM-Kanal für positive Stellwerte.
     * @param[in] reverse_channel PWM-Kanal für negative Stellwerte.
     * @param[in] control_ratio Normierter, vorzeichenbehafteter Reglerausgang.
     */
    void drive_motor(uint8_t forward_channel, uint8_t reverse_channel, float control_ratio) {
        const int16_t duty_counts = control::motor_pwm_counts(control_ratio);
        ledcWrite(forward_channel, duty_counts > 0 ? duty_counts : 0);
        ledcWrite(reverse_channel, duty_counts < 0 ? -duty_counts : 0);
    }

  public:
    /// @brief Richte Encoderinterrupts und PWM-Kanäle einmalig ein.
    void init() {
        // Encoder: Phase A (Interrupt) + Phase B (Richtung)
        pinMode(amr::hal::pin_enc_left_a, INPUT_PULLUP);
        pinMode(amr::hal::pin_enc_right_a, INPUT_PULLUP);
        pinMode(amr::hal::pin_enc_left_b, INPUT_PULLUP);
        pinMode(amr::hal::pin_enc_right_b, INPUT_PULLUP);
        attachInterrupt(digitalPinToInterrupt(amr::hal::pin_enc_left_a), isr_enc_left, CHANGE);
        attachInterrupt(digitalPinToInterrupt(amr::hal::pin_enc_right_a), isr_enc_right, CHANGE);

        // Motor-PWM: 4 Kanaele
        ledcSetup(amr::hal::pwm_ch_left_a, amr::pwm::motor_freq_hz, amr::pwm::motor_bits);
        ledcSetup(amr::hal::pwm_ch_left_b, amr::pwm::motor_freq_hz, amr::pwm::motor_bits);
        ledcSetup(amr::hal::pwm_ch_right_a, amr::pwm::motor_freq_hz, amr::pwm::motor_bits);
        ledcSetup(amr::hal::pwm_ch_right_b, amr::pwm::motor_freq_hz, amr::pwm::motor_bits);
        ledcAttachPin(amr::hal::pin_motor_left_a, amr::hal::pwm_ch_left_a);
        ledcAttachPin(amr::hal::pin_motor_left_b, amr::hal::pwm_ch_left_b);
        ledcAttachPin(amr::hal::pin_motor_right_a, amr::hal::pwm_ch_right_a);
        ledcAttachPin(amr::hal::pin_motor_right_b, amr::hal::pwm_ch_right_b);

        // LED-PWM: Kanal aus config.h
        ledcSetup(amr::pwm::led_channel, amr::pwm::led_freq_hz, amr::pwm::led_bits);
        ledcAttachPin(amr::hal::pin_led_mosfet, amr::pwm::led_channel);
    }

    /**
     * @brief Lies die beiden Encoderstände im kritischen Abschnitt.
     * @param[out] left_ticks Vorzeichenbehaftete Schritte des linken Rads.
     * @param[out] right_ticks Vorzeichenbehaftete Schritte des rechten Rads.
     */
    void readEncoders(int32_t &left_ticks, int32_t &right_ticks) {
        portENTER_CRITICAL(&mux_);
        left_ticks = encoder_left_count;
        right_ticks = encoder_right_count;
        portEXIT_CRITICAL(&mux_);
    }

    /**
     * @brief Stelle beide Motoren unabhängig ein (SIA-07).
     * @param[in] left_ratio Normierter Stellwert des linken Rads.
     * @param[in] right_ratio Normierter Stellwert des rechten Rads.
     */
    void setMotors(float left_ratio, float right_ratio) {
        drive_motor(amr::hal::pwm_ch_left_a, amr::hal::pwm_ch_left_b, left_ratio);
        drive_motor(amr::hal::pwm_ch_right_a, amr::hal::pwm_ch_right_b, right_ratio);
    }
};

} // namespace amr::hardware
