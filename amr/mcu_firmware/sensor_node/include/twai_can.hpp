/**
 * @file twai_can.hpp
 * @brief TWAI (CAN 2.0B) Treiber fuer AMR Sensor-Node
 * @note SA-10 und SA-20. Die Kennungen und Nutzdaten werden hier noch manuell kodiert.
 *
 * Sendet Sensor-Daten parallel zu micro-ROS via CAN-Bus (SN65HVD230).
 * Fire-and-forget: CAN-Fehler sind nicht fatal, micro-ROS bleibt primaer.
 * TWAI ist intern thread-safe — kein extra Mutex noetig.
 */

#pragma once

#include <cstdint>
#include <cstring>
#include <driver/twai.h>
#include "config_sensors.h"
#include "node_health.hpp"

namespace amr::drivers {

/** @brief Bediene die lokale TWAI-Schnittstelle der Sensorbasis. */
class TwaiCan {
  public:
    /**
     * TWAI-Treiber installieren und starten.
     * @return true bei Erfolg, false wenn kein Transceiver vorhanden
     */
    bool init() {
        twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(
            (gpio_num_t)amr::hal::pin_can_tx, (gpio_num_t)amr::hal::pin_can_rx, TWAI_MODE_NORMAL);
        g_config.tx_queue_len = 12;
        g_config.rx_queue_len = 16;
        g_config.intr_flags = 0; // Automatische Interrupt-Auswahl (Level 1 kann belegt sein)
        twai_timing_config_t t_config = TWAI_TIMING_CONFIG_1MBITS();
        twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();

        esp_err_t err = twai_driver_install(&g_config, &t_config, &f_config);
        if (err != ESP_OK)
            return false;
        if (twai_start() != ESP_OK) {
            twai_driver_uninstall();
            return false;
        }
        initialized_ = true;
        return true;
    }

    /** @brief Stoppe den Treiber und gib belegte Ressourcen frei. */
    void deinit() {
        if (!initialized_)
            return;
        twai_stop();
        twai_driver_uninstall();
        initialized_ = false;
    }

    /**
     * @brief Sende die Ultraschallentfernung als float32 auf 0x110.
     * @param[in] distance_m Gemessene Entfernung in Metern.
     */
    void send_range(float distance_m) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_range;
        msg.data_length_code = 4;
        memcpy(msg.data, &distance_m, 4);
        transmit(msg);
    }

    /**
     * @brief Sende den Kantenzustand auf 0x120 zyklisch und bei Änderung.
     * @param[in] cliff_detected Wahr bei erkannter Kante.
     * @return Wahr, wenn der Treiber den Frame angenommen hat.
     */
    bool send_cliff(bool cliff_detected) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_cliff;
        msg.data_length_code = 1;
        msg.data[0] = cliff_detected ? 0x01 : 0x00;
        return transmit(msg);
    }

    /**
     * @brief Kodiere 0x130 für IT-08 und SA-10 als vier int16 in Little Endian.
     * @param[in] acceleration_x_mps2 Beschleunigung der X-Achse in m/s².
     * @param[in] acceleration_y_mps2 Beschleunigung der Y-Achse in m/s².
     * @param[in] acceleration_z_mps2 Beschleunigung der Z-Achse in m/s².
     * @param[in] yaw_rate_radps Gierrate um die Z-Achse in rad/s.
     * @pre Endliche Werte von -32,768 bis 32,767 m/s² und -327,68 bis 327,67 rad/s.
     * @note Rohbereich -32768 bis 32767. Ein Schritt entspricht 0,001 m/s²
     * bzw. 0,01 rad/s. Die Umwandlung schneidet Nachkommastellen ab.
     * Ohne Sendebestätigung kann nur der Empfang nachgewiesen werden.
     */
    void send_imu_acceleration(float acceleration_x_mps2, float acceleration_y_mps2,
                               float acceleration_z_mps2, float yaw_rate_radps) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_imu_accel;
        msg.data_length_code = 8;
        const auto acceleration_x_raw = static_cast<int16_t>(acceleration_x_mps2 * 1000.0F);
        const auto acceleration_y_raw = static_cast<int16_t>(acceleration_y_mps2 * 1000.0F);
        const auto acceleration_z_raw = static_cast<int16_t>(acceleration_z_mps2 * 1000.0F);
        const auto yaw_rate_raw = static_cast<int16_t>(yaw_rate_radps * 100.0F);
        memcpy(&msg.data[0], &acceleration_x_raw, 2);
        memcpy(&msg.data[2], &acceleration_y_raw, 2);
        memcpy(&msg.data[4], &acceleration_z_raw, 2);
        memcpy(&msg.data[6], &yaw_rate_raw, 2);
        transmit(msg);
    }

    /**
     * @brief Sende den Richtungswinkel als float32 auf 0x131.
     * @param[in] heading_rad Gierwinkel in Radiant.
     */
    void send_imu_heading(float heading_rad) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_imu_heading;
        msg.data_length_code = 4;
        memcpy(msg.data, &heading_rad, 4);
        transmit(msg);
    }

    /**
     * @brief Sende Spannung, Strom und Leistung auf 0x140 in Millieinheiten.
     * @param[in] voltage_v Packspannung von 0 bis 65,535 V.
     * @param[in] current_a Vorzeichenbehafteter Strom von -32,768 bis 32,767 A.
     * @param[in] power_w Leistung von 0 bis 65,535 W.
     * @pre Die Eingaben sind endlich und im darstellbaren Bereich.
     */
    void send_battery(float voltage_v, float current_a, float power_w) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_battery;
        msg.data_length_code = 6;
        uint16_t voltage_mv = (uint16_t)(voltage_v * 1000.0f);
        int16_t current_ma = (int16_t)(current_a * 1000.0f);
        uint16_t power_mw = (uint16_t)(power_w * 1000.0f);
        memcpy(&msg.data[0], &voltage_mv, 2);
        memcpy(&msg.data[2], &current_ma, 2);
        memcpy(&msg.data[4], &power_mw, 2);
        transmit(msg);
    }

    /**
     * @brief Sende die Batteriesperre auf 0x141 zyklisch und bei Änderung.
     * @param[in] shutdown Wahr bei angeforderter Sperre.
     * @return Wahr, wenn der Treiber den Frame angenommen hat.
     */
    bool send_battery_shutdown(bool shutdown) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_battery_shutdown;
        msg.data_length_code = 1;
        msg.data[0] = shutdown ? 0x01 : 0x00;
        return transmit(msg);
    }

    /**
     * @brief Sende 0x1F0 mit Neustartgrund in Bit 6 und 7 und gesättigten Zählern.
     * @param[in] imu_ok Aktuelle IMU-Daten vorhanden.
     * @param[in] ina260_ok Aktuelle Batteriedaten vorhanden.
     * @param[in] pca9685_ok Servotreiber betriebsbereit.
     * @param[in] bat_shutdown Batteriesperre aktiv.
     * @param[in] core1_ok Vom Aufrufer gemeldeter Status des zweiten Kerns.
     * @param[in] i2c_errors Anzahl der I2C-Lesefehler.
     * @param[in] servo_errors Anzahl fehlgeschlagener Servozugriffe.
     * @param[in] servo_writes Anzahl erfolgreicher Servozugriffe.
     */
    void send_heartbeat(bool imu_ok, bool ina260_ok, bool pca9685_ok, bool bat_shutdown,
                        bool core1_ok, uint32_t i2c_errors = 0, uint32_t servo_errors = 0,
                        uint32_t servo_writes = 0) {
        twai_message_t msg = {};
        msg.identifier = amr::can::id_heartbeat;
        msg.data_length_code = 8;
        uint8_t flags = 0;
        if (imu_ok)
            flags |= (1 << 0);
        if (ina260_ok)
            flags |= (1 << 1);
        if (pca9685_ok)
            flags |= (1 << 2);
        if (bat_shutdown)
            flags |= (1 << 3);
        if (core1_ok)
            flags |= (1 << 4);
        static const uint8_t reset_bits = amr::health::resetCauseBits(esp_reset_reason());
        msg.data[0] = flags | reset_bits;
        msg.data[1] = (uint8_t)((millis() / 1000) & 0xFF);
        // Diagnostik-Zaehler (saturiert bei 65535)
        uint16_t i2c_count = (i2c_errors > 0xFFFF) ? 0xFFFF : (uint16_t)i2c_errors;
        uint16_t error_count = (servo_errors > 0xFFFF) ? 0xFFFF : (uint16_t)servo_errors;
        uint16_t write_count = (servo_writes > 0xFFFF) ? 0xFFFF : (uint16_t)servo_writes;
        memcpy(&msg.data[2], &i2c_count, 2);
        memcpy(&msg.data[4], &error_count, 2);
        memcpy(&msg.data[6], &write_count, 2);
        transmit(msg);
    }

    /**
     * @brief Frage den CAN-Empfang ohne Wartezeit ab.
     * @param[out] rx_msg Empfangene Nachricht bei Erfolg.
     * @return Falsch ohne gültigen Empfang oder bei inaktivem Treiber.
     */
    bool receive_message(twai_message_t &rx_msg) {
        if (!initialized_)
            return false;
        return twai_receive(&rx_msg, pdMS_TO_TICKS(0)) == ESP_OK;
    }

    /**
     * @brief Prüfe den Wiederanlauf nach einem Bus-Off.
     * @param[in] now_ms Lokale Zeit seit dem Start in Millisekunden.
     * @return Wahr bei gerade erfolgtem Neustart.
     */
    bool recover(uint32_t now_ms) { return initialized_ && recovery_.poll(now_ms); }

  private:
    bool initialized_ = false;
    amr::health::BusRecovery recovery_;

    bool transmit(twai_message_t &msg) {
        return initialized_ &&
               twai_transmit(&msg, pdMS_TO_TICKS(amr::can::tx_timeout_ms)) == ESP_OK;
    }
};

} // namespace amr::drivers
