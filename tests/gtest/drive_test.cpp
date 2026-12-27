// Drive-Knoten: gesendete CAN-Rahmen gegen die DBC, dazu Regler und Kinematik.
#include "Arduino.h"
#include "esp_system.h"
#include "diff_drive_kinematics.hpp"
#include "pid_controller.hpp"
#include "sent_frame.hpp"
#include "twai_can.hpp"

using namespace amr;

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
