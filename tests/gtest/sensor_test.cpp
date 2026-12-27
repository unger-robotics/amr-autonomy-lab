// Sensor-Knoten: gesendete CAN-Rahmen gegen die DBC.
#include "Arduino.h"
#include "esp_system.h"
#include "sent_frame.hpp"
#include "stop_event.hpp"
#include "twai_can.hpp"
#include <vector>

using namespace amr;

// Die Firmware schneidet beim Umrechnen in int16 ab: hoechstens eine Stufe Abweichung.
constexpr double milli = 0.0011, centi = 0.011;

class SensorCan : public testing::Test {
  protected:
    drivers::TwaiCan can;
    void SetUp() override { ASSERT_TRUE(can.init()); }
};

TEST_F(SensorCan, Range) {
    can.sendRange(0.35F);
    EXPECT_FLOAT_EQ(SENT(sensor_range, SENSOR_RANGE).range_front, 0.35F);
}

TEST_F(SensorCan, Cliff) {
    for (bool cliff : {true, false}) {
        EXPECT_TRUE(can.sendCliff(cliff));
        EXPECT_EQ(SENT(sensor_cliff, SENSOR_CLIFF).cliff_detected, cliff);
    }
}

TEST_F(SensorCan, ImuAccel) {
    can.sendImuAccel(0.25F, -1.5F, 9.81F, -1.57F);
    const auto msg = SENT(sensor_imu_acc, SENSOR_IMU_ACC);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_x_decode(msg.accel_x), 0.25, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_y_decode(msg.accel_y), -1.5, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_accel_z_decode(msg.accel_z), 9.81, milli);
    EXPECT_NEAR(amr_vehicle_sensor_imu_acc_gyro_z_decode(msg.gyro_z), -1.57, centi);
}

TEST_F(SensorCan, ImuHeading) {
    can.sendImuHeading(-3.1F);
    EXPECT_FLOAT_EQ(SENT(sensor_imu_heading, SENSOR_IMU_HEADING).heading, -3.1F);
}

TEST_F(SensorCan, Battery) {
    can.sendBattery(12.6F, -1.5F, 18.9F);
    const auto msg = SENT(sensor_battery, SENSOR_BATTERY);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_voltage_decode(msg.battery_voltage), 12.6,
                milli);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_current_decode(msg.battery_current), -1.5,
                milli);
    EXPECT_NEAR(amr_vehicle_sensor_battery_battery_power_decode(msg.battery_power), 18.9, milli);
}

TEST_F(SensorCan, BatteryShutdown) {
    for (bool shutdown : {true, false}) {
        EXPECT_TRUE(can.sendBatteryShutdown(shutdown));
        const auto msg = SENT(sensor_battery_shutdown, SENSOR_BATTERY_SHUTDOWN);
        EXPECT_EQ(msg.battery_shutdown, shutdown);
    }
}

TEST_F(SensorCan, Heartbeat) {
    mock_reset_reason = ESP_RST_BROWNOUT;
    clock_ms = 258'000;                                              // Laufzeit modulo 256: 2 s
    can.sendHeartbeat(true, false, true, false, true, 7, 70'000, 9); // Zaehler endet bei 65535
    const auto msg = SENT(sensor_heartbeat, SENSOR_HEARTBEAT);
    EXPECT_EQ(msg.sensor_imu_ok, 1);
    EXPECT_EQ(msg.sensor_ina260_ok, 0);
    EXPECT_EQ(msg.sensor_pca9685_ok, 1);
    EXPECT_EQ(msg.sensor_bat_shutdown_flag, 0);
    EXPECT_EQ(msg.sensor_core1_ok, 1);
    EXPECT_EQ(msg.sensor_reset_cause, 3);
    EXPECT_EQ(msg.sensor_uptime_mod256, 2);
    EXPECT_EQ(msg.sensor_i2c_err, 7);
    EXPECT_EQ(msg.sensor_servo_err, 65535);
    EXPECT_EQ(msg.sensor_servo_ok, 9);
}

// Bei bus-off meldet der Treiber den Fehlschlag, damit der Stopp wiederholt wird.
TEST_F(SensorCan, StopReportsFailedTransmit) {
    Twai.state = TWAI_STATE_BUS_OFF;
    EXPECT_FALSE(can.sendCliff(true));
    EXPECT_FALSE(can.sendBatteryShutdown(true));
}

// Sendeplan ueber 2 s, danach wiederholt er sich: Zykluszeiten aus der DBC, je Schritt hoechstens
// ein Rahmen. Bis 3.2.0 lagen bis zu vier hintereinander, am Pi 5 ging 0x130 dabei verloren.
TEST(SendPlan, AtMostOneFramePerStep) {
    struct Entry {
        can::SendSlot slot;
        uint32_t cycle_ms, sent;
    };
    std::vector<Entry> plan = {
        {can::slot_range, AMR_VEHICLE_SENSOR_RANGE_CYCLE_TIME_MS, 0},
        {can::slot_cliff, AMR_VEHICLE_SENSOR_CLIFF_CYCLE_TIME_MS, 0},
        {can::slot_imu_accel, AMR_VEHICLE_SENSOR_IMU_ACC_CYCLE_TIME_MS, 0},
        {can::slot_imu_heading, AMR_VEHICLE_SENSOR_IMU_HEADING_CYCLE_TIME_MS, 0},
        {can::slot_battery, AMR_VEHICLE_SENSOR_BATTERY_CYCLE_TIME_MS, 0},
        {can::slot_battery_shutdown, AMR_VEHICLE_SENSOR_BATTERY_SHUTDOWN_CYCLE_TIME_MS, 0},
        {can::slot_heartbeat, AMR_VEHICLE_SENSOR_HEARTBEAT_CYCLE_TIME_MS, 0},
    };
    constexpr uint32_t duration_ms = 2000;
    for (uint32_t step = 0; step < duration_ms / can::send_step_ms; ++step) {
        uint32_t frames = 0;
        for (auto &entry : plan) {
            const uint32_t due = entry.slot.due(step);
            entry.sent += due;
            frames += due;
        }
        EXPECT_LE(frames, 1U) << "Schritt " << step;
    }
    for (const auto &entry : plan)
        EXPECT_EQ(entry.sent, duration_ms / entry.cycle_ms) << "Versatz " << entry.slot.offset_ms;
}

// Die Kante wartet nicht auf ihren Sendeplatz und verschiebt ihn auch nicht.
TEST(SendPlan, EdgeIsSentAtOnceAndKeepsSlot) {
    sensors::Event edge;
    std::vector<uint32_t> sent;
    for (uint32_t step = 0; step < 40; ++step) {
        const bool cliff = step >= 14 && step < 27;
        edge.publish(cliff, can::slot_cliff.due(step), [&](bool flag) {
            EXPECT_EQ(flag, cliff);
            sent.push_back(step);
            return true;
        });
    }
    // Schritt 0: erster Zustand nach dem Start. 14 und 27: Aenderungen. Sonst alle 50 ms ab 5 ms.
    EXPECT_EQ(sent, (std::vector<uint32_t>{0, 1, 11, 14, 21, 27, 31}));
}

// Volle Warteschlange: Stopp und zyklische Wiederholung werden im naechsten Schritt nachgeholt.
TEST(SendPlan, FailedSendIsRepeatedNextStep) {
    sensors::Event event;
    std::vector<bool> sent;
    const auto step = [&](bool requested, bool due, bool queue_free) {
        return event.publish(requested, due, [&](bool flag) {
            if (queue_free)
                sent.push_back(flag);
            return queue_free;
        });
    };
    EXPECT_TRUE(step(false, false, true));
    EXPECT_FALSE(step(true, false, false)); // Stopp trifft auf volle Warteschlange
    EXPECT_TRUE(step(false, false, true));  // Stopp kommt trotzdem hinaus
    EXPECT_TRUE(step(false, false, true));  // danach der aktuelle Zustand
    EXPECT_FALSE(step(false, true, false)); // Sendeplatz faellt aus
    EXPECT_TRUE(step(false, false, true));
    EXPECT_FALSE(step(false, false, true)); // nichts mehr offen
    EXPECT_EQ(sent, (std::vector<bool>{false, true, false, false}));
}
