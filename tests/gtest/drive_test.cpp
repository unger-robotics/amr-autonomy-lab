// Drive-Knoten: gesendete CAN-Rahmen gegen die DBC, dazu Regler und Kinematik.
#include "Arduino.h"
#include "core_watchdog.hpp"
#include "drive_safety.hpp"
#include "motor_pwm.hpp"
#include <limits>
#include <utility>
#include "esp_system.h"
#include "diff_drive_kinematics.hpp"
#include "pid_controller.hpp"
#include "sent_frame.hpp"
#include "twai_can.hpp"

using namespace amr;

// SIA-04/12/17: Versetze den ersten Prüftakt relativ zur letzten gültigen Meldung.
// Geprüft wird die Sperrentscheidung. Die Pinlaufzeit ist am Fahrzeug separat zu messen.
TEST(DriveSafety, detects_loss_on_first_due_tick_at_every_phase) {
    static_assert(timing::base_period_ms == 10);
    for (uint32_t phase_ms = 0; phase_ms < 10; ++phase_ms) {
        control::DriveSafety serial, cliff;
        control::DriveInput command;
        command.velocity_x_mps = 0.2F;
        command.sequence = 1;
        command.ros.receive(false, 0);
        cliff.receive(can::id_cliff_rx, 1, 0, 0);
        for (uint32_t now_ms = phase_ms; now_ms < 520; now_ms += timing::base_period_ms) {
            EXPECT_EQ(serial.inhibit(command, now_ms), now_ms >= 500);
            EXPECT_EQ(cliff.inhibit(command, now_ms), now_ms >= 200);
        }
    }
}

// SIA-07: Die PID-Meldung auf 0x220 liegt vor der Totzone der Endstufe.
TEST(MotorPwm, limits_each_direction_and_keeps_raw_telemetry) {
    EXPECT_EQ(control::pid_output_counts(0.08F), 20);
    EXPECT_EQ(control::pid_output_counts(-0.079F), -20);
    for (const int direction : {-1, 1}) {
        EXPECT_EQ(control::motor_pwm_counts(direction * 0.079F), 0);
        EXPECT_EQ(control::motor_pwm_counts(direction * 0.08F), direction * 35);
        EXPECT_EQ(control::motor_pwm_counts(direction * 0.081F), direction * 35);
        EXPECT_EQ(control::motor_pwm_counts(direction * 0.5F), direction * 127);
        EXPECT_EQ(control::motor_pwm_counts(direction * 0.999F), direction * 254);
        EXPECT_EQ(control::motor_pwm_counts(direction * 1.0F), direction * 255);
        EXPECT_EQ(control::motor_pwm_counts(direction * 1.001F), direction * 255);
        EXPECT_EQ(control::motor_pwm_counts(direction * 1.0e30F), direction * 255);
    }
}

// SIA-07: Ungültige Stellwerte dürfen auch die Ganzzahlwandlung nicht erreichen.
TEST(MotorPwm, zeros_invalid_outputs) {
    constexpr float infinity = std::numeric_limits<float>::infinity();
    for (const float control_ratio :
         {0.0F, infinity, -infinity, std::numeric_limits<float>::quiet_NaN()}) {
        EXPECT_EQ(control::motor_pwm_counts(control_ratio), 0);
        EXPECT_EQ(control::pid_output_counts(control_ratio), 0);
    }
}

// SIA-05: Eine Änderung vor der Grenze verwirft die ganze bisherige Folge.
TEST(CoreWatchdog, trips_on_fiftieth_unchanged_sample_and_resets_on_wrap) {
    static_assert(timing::watchdog_miss_limit == 50);
    control::CoreWatchdog watchdog(timing::watchdog_miss_limit);
    for (const uint32_t heartbeat : {1U, UINT32_MAX}) {
        EXPECT_FALSE(watchdog.observe(heartbeat));
        for (int comparison = 1; comparison <= 49; ++comparison)
            EXPECT_FALSE(watchdog.observe(heartbeat));
    }
    EXPECT_TRUE(watchdog.observe(UINT32_MAX));
    EXPECT_TRUE(watchdog.observe(UINT32_MAX));
    EXPECT_FALSE(watchdog.observe(0));
    EXPECT_FALSE(watchdog.observe(0));
}

// SIA-04 und SIA-17: Auch über den Überlauf darf ein alter Befehl nicht wieder wirken.
TEST(DriveSafety, expires_at_five_hundred_ms_and_requires_another_command) {
    control::DriveSafety safety;
    control::DriveInput command;
    command.sequence = 1;
    command.received_at_ms = UINT32_MAX - 100;
    command.ros.receive(false, command.received_at_ms);
    EXPECT_FALSE(safety.inhibit(command, command.received_at_ms + 499));
    EXPECT_TRUE(safety.inhibit(command, command.received_at_ms + 500));
    EXPECT_TRUE(safety.inhibit(command, command.received_at_ms + 501));
    command.received_at_ms += 502;
    EXPECT_TRUE(safety.inhibit(command, command.received_at_ms));
    ++command.sequence;
    EXPECT_FALSE(safety.inhibit(command, command.received_at_ms));
}

// SIA-12: Auch eine neue Fahrt rückwärts oder eine Drehung bleibt bei Ausfall gesperrt.
TEST(DriveSafety, monitors_cliff_after_first_frame_in_all_directions) {
    for (const auto &motion : {std::pair{0.2F, 0.0F}, std::pair{-0.2F, 0.0F}, std::pair{0.0F, 0.5F},
                               std::pair{0.0F, -0.5F}}) {
        control::DriveSafety safety;
        control::DriveInput command;
        command.velocity_x_mps = motion.first;
        command.yaw_rate_radps = motion.second;
        command.sequence = 1;
        command.ros.receive(false, 0);
        EXPECT_FALSE(safety.inhibit(command, 201));
        safety.receive(can::id_cliff_rx, 1, 0, 210);
        EXPECT_FALSE(safety.inhibit(command, 409));
        ++command.sequence;
        EXPECT_TRUE(safety.inhibit(command, 410));
        safety.receive(can::id_cliff_rx, 1, 0, 411);
        EXPECT_TRUE(safety.inhibit(command, 411));
        ++command.sequence;
        EXPECT_FALSE(safety.inhibit(command, 412));
        safety.receive(can::id_cliff_rx, 0, 0, 413);
        EXPECT_TRUE(safety.inhibit(command, 413));
    }
}

class DriveCan : public testing::Test {
  protected:
    drivers::TwaiCan can;
    void SetUp() override { ASSERT_TRUE(can.init()); }
};

TEST_F(DriveCan, OdomPosition) {
    can.sendOdomPos(1.25F, -0.5F);
    const auto msg = SENT(drive_odom_xy, DRIVE_ODOM_XY);
    EXPECT_FLOAT_EQ(msg.odom_x, 1.25F);
    EXPECT_FLOAT_EQ(msg.odom_y, -0.5F);
}

TEST_F(DriveCan, OdomHeading) {
    can.sendOdomHeading(-1.57F, 0.2F);
    const auto msg = SENT(drive_odom_heading_speed, DRIVE_ODOM_HEADING_SPEED);
    EXPECT_FLOAT_EQ(msg.odom_theta, -1.57F);
    EXPECT_FLOAT_EQ(msg.odom_v_linear, 0.2F);
}

TEST_F(DriveCan, WheelSpeed) {
    can.sendEncoder(2.8F, -2.9F);
    const auto msg = SENT(drive_wheel_speed, DRIVE_WHEEL_SPEED);
    EXPECT_FLOAT_EQ(msg.wheel_speed_left, 2.8F);
    EXPECT_FLOAT_EQ(msg.wheel_speed_right, -2.9F);
}

TEST_F(DriveCan, MotorPwm) {
    can.sendMotorPwm(-255, 48);
    const auto msg = SENT(drive_motor_pwm, DRIVE_MOTOR_PWM);
    EXPECT_EQ(msg.motor_pwm_left, -255);
    EXPECT_EQ(msg.motor_pwm_right, 48);
}

TEST_F(DriveCan, Heartbeat) {
    mock_reset_reason = ESP_RST_BROWNOUT;
    clock_ms = 258'000; // Laufzeit modulo 256: 2 s
    can.sendHeartbeat(true, false, true, false, true, false);
    const auto msg = SENT(drive_heartbeat, DRIVE_HEARTBEAT);
    EXPECT_EQ(msg.drive_encoder_ok, 1);
    EXPECT_EQ(msg.drive_motor_ok, 0);
    EXPECT_EQ(msg.drive_pid_active, 1);
    EXPECT_EQ(msg.drive_bat_shutdown, 0);
    EXPECT_EQ(msg.drive_core1_ok, 1);
    EXPECT_EQ(msg.drive_failsafe_active, 0);
    EXPECT_EQ(msg.drive_reset_cause, 3);
    EXPECT_EQ(msg.drive_uptime_mod256, 2);
}

// Sendeplan ueber 2 s, danach wiederholt er sich: Zykluszeiten aus der DBC, nie mehr als zwei
// Rahmen je Regelzyklus. Bis 4.2.0 lagen vier hintereinander, am Pi 5 ging 0x200 dabei verloren.
TEST(SendPlan, AtMostTwoFramesPerCycle) {
    uint32_t odom = 0, encoder = 0, motor_pwm = 0, heartbeat = 0;
    constexpr uint32_t duration_ms = 2000;
    for (uint32_t n = 0; n < duration_ms / timing::control_loop_period_ms; ++n) {
        const uint32_t frames = 2U * can::slot_odom.due(n) + can::slot_encoder.due(n) +
                                can::slot_motor_pwm.due(n) + can::slot_heartbeat.due(n);
        EXPECT_LE(frames, 2U) << "Regelzyklus " << n;
        odom += can::slot_odom.due(n);
        encoder += can::slot_encoder.due(n);
        motor_pwm += can::slot_motor_pwm.due(n);
        heartbeat += can::slot_heartbeat.due(n);
    }
    EXPECT_EQ(odom, duration_ms / AMR_VEHICLE_DRIVE_ODOM_XY_CYCLE_TIME_MS);
    EXPECT_EQ(odom, duration_ms / AMR_VEHICLE_DRIVE_ODOM_HEADING_SPEED_CYCLE_TIME_MS);
    EXPECT_EQ(encoder, duration_ms / AMR_VEHICLE_DRIVE_WHEEL_SPEED_CYCLE_TIME_MS);
    EXPECT_EQ(motor_pwm, duration_ms / AMR_VEHICLE_DRIVE_MOTOR_PWM_CYCLE_TIME_MS);
    EXPECT_EQ(heartbeat, duration_ms / AMR_VEHICLE_DRIVE_HEARTBEAT_CYCLE_TIME_MS);
}

// Beide Stoppsignale kommen vom Sensor-Knoten, ihre Kennungen stehen in der DBC.
TEST(DriveSafety, StopIds) {
    EXPECT_EQ(can::id_cliff_rx, AMR_VEHICLE_SENSOR_CLIFF_FRAME_ID);
    EXPECT_EQ(can::id_battery_shutdown_rx, AMR_VEHICLE_SENSOR_BATTERY_SHUTDOWN_FRAME_ID);
}

constexpr float dt = timing::control_loop_period_ms / 1000.0F;

TEST(Pid, ProportionalAndLimit) {
    control::PidController pid(0.4F, 0, 0, -1, 1);
    EXPECT_FLOAT_EQ(pid.compute(3, 2, dt), 0.4F);
    EXPECT_FLOAT_EQ(pid.compute(100, 0, dt), 1);
    EXPECT_FLOAT_EQ(pid.compute(-100, 0, dt), -1);
}

// Ohne Begrenzung waere der I-Anteil nach 20 s bei 200, und der Ausgang bliebe auf 1 stehen.
TEST(Pid, AntiWindup) {
    control::PidController pid(0.4F, 0.1F, 0, -1, 1);
    for (int n = 0; n < 1000; ++n)
        pid.compute(100, 0, dt);
    EXPECT_NEAR(pid.compute(0, 1, dt), 1 - 0.1F * dt - 0.4F, 1e-5);
}

TEST(Pid, DerivativeFilter) {
    control::PidController pid(0, 0, 1, -100, 100);
    const float alpha = dt / (pid::d_filter_tau + dt);
    EXPECT_NEAR(pid.compute(1, 0, dt), alpha / dt, 1e-4);
    EXPECT_NEAR(pid.compute(1, 0, dt), alpha / dt * (1 - alpha), 1e-4);
}

TEST(Pid, Reset) {
    control::PidController pid(0.4F, 0.1F, 0.1F, -1, 1);
    pid.compute(5, 0, dt);
    pid.reset();
    EXPECT_FLOAT_EQ(pid.compute(0, 0, dt), 0);
}

class Kinematics : public testing::Test {
  protected:
    kinematics::DiffDriveKinematics robot{kinematics::wheel_radius, kinematics::wheel_base};
    kinematics::RobotState drive(float v, float omega, int cycles) {
        const auto wheels = robot.computeMotorSpeeds(v, omega);
        kinematics::RobotState state{};
        for (int n = 0; n < cycles; ++n)
            state = robot.updateOdometry(wheels.left_rad_s, wheels.right_rad_s, dt);
        return state;
    }
};

TEST_F(Kinematics, WheelSpeeds) {
    const auto straight = robot.computeMotorSpeeds(0.2F, 0);
    EXPECT_FLOAT_EQ(straight.left_rad_s, 0.2F / kinematics::wheel_radius);
    EXPECT_FLOAT_EQ(straight.right_rad_s, straight.left_rad_s);
    const auto left_turn = robot.computeMotorSpeeds(0, 1); // positiv dreht nach links (REP-103)
    EXPECT_GT(left_turn.right_rad_s, 0);
    EXPECT_FLOAT_EQ(left_turn.left_rad_s, -left_turn.right_rad_s);
}

TEST_F(Kinematics, StraightOdometry) {
    const auto state = drive(0.2F, 0, 50); // 1 s
    EXPECT_NEAR(state.x, 0.2, 1e-4);
    EXPECT_NEAR(state.y, 0, 1e-6);
    EXPECT_NEAR(state.theta, 0, 1e-6);
}

TEST_F(Kinematics, HeadingWrapsAtPi) {
    EXPECT_NEAR(drive(0, 1, 200).theta, 4 - 2 * M_PI, 1e-3);   // 4 rad
    EXPECT_NEAR(drive(0, -1, 400).theta, -4 + 2 * M_PI, 1e-3); // zurueck auf -4 rad
}
