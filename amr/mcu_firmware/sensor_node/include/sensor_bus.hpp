#pragma once
#include "ina260.hpp"
#include "mpu6050.hpp"
#include "pca9685.hpp"
#include <algorithm>
#include <cmath>

namespace amr::sensors {
struct Power {
    bool valid = false;
    bool inhibit = true;
    uint32_t stamp = 0;
    float voltage = 0, current = 0, watts = 0;
    uint8_t good = 0;

    bool fresh(uint32_t now) const { return valid && now - stamp < timing::battery_stale_ms; }
    bool stop(uint32_t now) const { return inhibit || !fresh(now); }

    void update(uint32_t now, bool ok, float v, float i, float p) {
        if (!fresh(now)) {
            inhibit = true;
            good = 0;
        }
        valid = ok && v > 0 && v <= battery::measurement_max_v;
        if (!valid) {
            inhibit = true;
            good = 0;
            return;
        }
        stamp = now;
        voltage = v;
        current = i;
        watts = p;
        if (v < battery::threshold_motor_shutdown_v)
            inhibit = true;
        if (inhibit && v > battery::threshold_motor_shutdown_v + battery::threshold_hysteresis_v) {
            if (++good >= timing::recovery_samples)
                inhibit = false;
        } else {
            good = 0;
        }
    }
};

struct Motion {
    float ax = 0, ay = 0, az = 0, gx = 0, gy = 0, gz = 0, heading = 0;
    uint32_t stamp = 0;
    bool valid = false;
};
struct Command {
    float pan = 90, tilt = 90;
    float step = servo::ramp_deg_per_step;
};
// Servo-Rampe: begrenzt Geschwindigkeit und Beschleunigung, bremst vor dem Ziel ab.
struct Ramp {
    float pos = 90, vel = 0; // Grad, Grad je Servotakt

    Ramp next(float target, float max_step) const {
        constexpr float accel = servo::ramp_accel_deg;
        const float left = target - pos;
        float want = left;
        if (std::fabs(left) > accel) {
            // Groesste Geschwindigkeit, aus der accel je Takt noch bis zum Ziel bremst.
            const float brake =
                std::sqrt(accel * accel / 4 + 2 * accel * std::fabs(left)) - accel / 2;
            want = std::copysign(std::min(brake, max_step), left);
        }
        const float v = std::clamp(want, vel - accel, vel + accel);
        return {pos + v, v};
    }
};
struct BusState {
    Power power;
    Motion motion;
    bool servo_ok = false;
    uint32_t read_errors = 0, servo_errors = 0, servo_writes = 0;
};

// Nur der I2C-Task veraendert diesen Zustand. Keine Wartezeit auf ROS oder CAN.
class SensorBus {
    drivers::INA260 monitor;
    drivers::PCA9685 pwm;
    drivers::MPU6050 gyro;
    bool have_ina = false, have_pwm = false, have_imu = false;
    bool off_confirmed = false;
    uint32_t last_battery = 0, last_imu_us = 0, last_servo = 0, last_retry = 0;
    Ramp pan, tilt;
    BusState state;

    void disable() {
        // Ein fehlgeschlagener Auftrag bleibt bis zur Bestaetigung faellig.
        pan.vel = tilt.vel = 0; // nach der Freigabe aus der Ruhe anfahren
        off_confirmed = pwm.allOff();
        state.servo_ok = have_pwm && off_confirmed;
        if (!off_confirmed)
            ++state.servo_errors;
    }

    void applyServo(uint32_t now, const Command &cmd) {
        if (state.power.stop(now) || !have_pwm || !state.servo_ok) {
            if (!off_confirmed)
                disable();
            return;
        }
        if (now - last_servo < timing::servo_period_ms)
            return;
        // Festes Raster: now liegt nach einer Batteriemessung bis 1 ms spaeter.
        last_servo += timing::servo_period_ms;
        if (now - last_servo >= timing::servo_period_ms)
            last_servo = now;
        // Es faehrt immer nur eine Achse, die andere haelt: kleinere Stromspitzen.
        // Eine begonnene Fahrt laeuft zu Ende, sonst kommt Pan zuerst.
        Ramp next_pan = pan, next_tilt = tilt;
        if (tilt.vel == 0 && (pan.vel != 0 || pan.pos != cmd.pan))
            next_pan = pan.next(cmd.pan, cmd.step);
        else
            next_tilt = tilt.next(cmd.tilt, cmd.step);
        off_confirmed = false;
        if (!pwm.writePair(next_pan.pos, next_tilt.pos)) {
            ++state.servo_errors;
            // Nach einem Reset kann auch die Auto-Inkrementierung verloren sein.
            have_pwm = false;
            disable();
            return;
        }
        ++state.servo_writes;
        pan = next_pan;
        tilt = next_tilt;
    }

  public:
    void init() {
        // Vor der Kalibrierung PWM sperren. Keine Neutralfahrt beim Booten.
        state.servo_ok = off_confirmed = have_pwm = pwm.init();
        have_imu = gyro.init() && gyro.calibrateGyro(imu::calibration_samples);
        have_ina = monitor.init();
        last_battery = last_retry = millis();
        if (!have_ina || !have_imu)
            ++state.read_errors;
        if (!have_pwm)
            ++state.servo_errors;
    }
    bool hasImu() const { return have_imu; }
    bool hasMonitor() const { return have_ina; }
    bool hasServo() const { return have_pwm; }

    const BusState &tick(const Command &cmd, float encoder_heading) {
        uint32_t now = millis();
        if (now - last_retry >= 1000) {
            last_retry = now;
            if (!have_ina) {
                have_ina = monitor.init();
                last_battery = now; // erste vollstaendige Wandlung abwarten
            }
            if (!have_pwm)
                state.servo_ok = off_confirmed = have_pwm = pwm.init();
        }
        if (now - last_battery >= timing::battery_sample_period_ms) {
            last_battery = now;
            float v = 0, i = 0, p = 0;
            bool ok = have_ina && monitor.read(v, i, p);
            if (!ok) {
                ++state.read_errors;
                have_ina = false;
            }
            state.power.update(millis(), ok, v, i, p);
        }
        applyServo(millis(), cmd);
        auto &m = state.motion;
        m.valid = have_imu && gyro.read(m.ax, m.ay, m.az, m.gx, m.gy, m.gz);
        if (m.valid) {
            uint32_t us = micros();
            float dt =
                last_imu_us ? (us - last_imu_us) * 1e-6f : timing::imu_sample_period_ms * 0.001f;
            last_imu_us = us;
            m.heading = gyro.updateHeading(encoder_heading, m.gz, dt);
            m.stamp = millis();
        } else if (have_imu) {
            ++state.read_errors;
        }
        return state;
    }
};
} // namespace amr::sensors
