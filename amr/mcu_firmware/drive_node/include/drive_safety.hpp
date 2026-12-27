/**
 * @file drive_safety.hpp
 * @brief SIA-04, SIA-08 und SIA-12 im seriellen Fahrkern.
 */
#pragma once
#include "config_drive.h"

namespace amr::control {
/// @brief Merke Empfang und Stoppflanken einer einzelnen Schutzquelle.
struct Channel {
    bool seen = false;           ///< Mindestens eine Meldung empfangen.
    bool stop = false;           ///< Letzter Zustand dieser Quelle.
    uint32_t received_at_ms = 0; ///< Lokale Empfangszeit in Millisekunden.
    uint32_t trips = 0;          ///< Anzahl steigender Stoppflanken.

    /**
     * @brief Erfasse auch kurze Sperren zwischen zwei Regeltakten.
     * @param[in] must_stop Wahr bei angeforderter Sperre.
     * @param[in] now_ms Lokale Empfangszeit in Millisekunden.
     */
    void receive(bool must_stop, uint32_t now_ms) {
        if (must_stop && !stop)
            ++trips;
        seen = true;
        stop = must_stop;
        received_at_ms = now_ms;
    }

    /**
     * @brief Prüfe das Alter über einen Überlauf des Millisekundenzählers hinweg.
     * @param[in] now_ms Lokaler Prüfzeitpunkt in Millisekunden.
     * @param[in] timeout_ms Gültigkeitsdauer in Millisekunden.
     * @return Wahr bei vorhandenem Wert mit Alter strikt unter der Frist.
     */
    bool fresh(uint32_t now_ms, uint32_t timeout_ms) const {
        return seen && now_ms - received_at_ms < timeout_ms;
    }
};

/// @brief Übernimm den seriellen Befehl und Batteriestatus als gemeinsame Momentaufnahme.
struct DriveInput {
    Channel ros;                 ///< Batteriemeldung über micro-ROS.
    uint32_t received_at_ms = 0; ///< Lokaler Zeitstempel im Fahrbefehls-Callback.
    uint32_t sequence = 0;       ///< Befehlsfolge für die Wiederanlaufsperre.
    float velocity_x_mps = 0;    ///< Sollgeschwindigkeit entlang der Fahrzeugachse in m/s.
    float yaw_rate_radps = 0;    ///< Sollgierrate in rad/s.
    float motor_limit_pct = 100; ///< Skalierung beider Radsollwerte von 0 bis 100 Prozent.
};

/// @brief Verknüpfe die unabhängigen Sperren vor jedem Regleraufruf.
class DriveSafety {
    Channel battery_, cliff_;
    uint32_t blocked_sequence_ = 0, ros_trips_ = 0;
    bool stop_seen_ = false;
    uint32_t phase_ = 0;

  public:
    /**
     * @brief Verarbeite nur die beiden Schutzmeldungen des CAN-Direktpfads.
     * @param[in] frame_id CAN-Kennung eines Standarddatenframes.
     * @param[in] length_bytes Länge der Nutzdaten in Byte.
     * @param[in] code Nur ein einzelnes Nullbyte gibt diesen Pfad frei.
     * @param[in] now_ms Lokale Empfangszeit in Millisekunden.
     */
    void receive(uint32_t frame_id, uint8_t length_bytes, uint8_t code, uint32_t now_ms) {
        if (frame_id != can::id_battery_shutdown_rx && frame_id != can::id_cliff_rx)
            return;
        const bool must_stop = length_bytes != 1 || code != 0;
        stop_seen_ |= must_stop;
        Channel &channel = frame_id == can::id_battery_shutdown_rx ? battery_ : cliff_;
        channel.receive(must_stop, now_ms);
    }

    /**
     * @brief Prüfe beide Batteriepfade, ohne eine fremde Sperre zu quittieren.
     * @param[in] ros Batteriestatus aus der aktuellen Momentaufnahme.
     * @param[in] now_ms Lokaler Prüfzeitpunkt in Millisekunden.
     * @return Wahr bei aktiver Sperre oder wenn beide Statusmeldungen fehlen oder veraltet sind.
     */
    bool battery_stop(const Channel &ros, uint32_t now_ms) const {
        return ros.stop || battery_.stop ||
               !(ros.fresh(now_ms, timing::battery_status_timeout_ms) ||
                 battery_.fresh(now_ms, timing::battery_status_timeout_ms));
    }

    /**
     * @brief Prüfe alle Richtungen und merke bei einer Sperre die letzte Befehlsfolge.
     * @param[in] command Momentaufnahme mit seriellem Fahrbefehl und Batteriestatus.
     * @param[in] now_ms Lokaler Zeitpunkt des Grundtakts in Millisekunden.
     * @return Wahr bei Sperre oder wenn seit der letzten Sperre kein neuer Befehl vorliegt.
     */
    bool inhibit(const DriveInput &command, uint32_t now_ms) {
        const bool ros_trip = command.ros.trips != ros_trips_;
        ros_trips_ = command.ros.trips;
        // SIA-12 wird im Referenzpfad erst nach der ersten Kantenmeldung scharf.
        const bool cliff_missing = cliff_.seen && !cliff_.fresh(now_ms, timing::cliff_timeout_ms);
        const bool expired = now_ms - command.received_at_ms >= timing::failsafe_timeout_ms;
        const bool blocked = stop_seen_ || ros_trip || battery_stop(command.ros, now_ms) ||
                             cliff_.stop || cliff_missing || expired;
        stop_seen_ = false;
        if (blocked)
            blocked_sequence_ = command.sequence;
        return blocked || command.sequence == blocked_sequence_;
    }

    /**
     * @brief Zähle pro Grundtakt einen Schritt unabhängig vom Sperrzustand.
     * @return Wahr, wenn der langsamere PID-Regeltakt fällig ist.
     */
    bool pid_due() {
        phase_ = (phase_ + 1) % timing::pid_divider;
        return phase_ == 0;
    }
};
} // namespace amr::control
