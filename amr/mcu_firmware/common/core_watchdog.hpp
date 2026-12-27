/**
 * @file core_watchdog.hpp
 * @brief SIA-05 überwacht den Fortschritt von Core 1 unabhängig vom CAN-Bus.
 */
#pragma once
#include <cstdint>

namespace amr::control {
/// @brief Zähle auf Core 0 unveränderte Beobachtungen seit dem letzten Fortschritt.
class CoreWatchdog {
    uint32_t previous_heartbeat_ = 0;
    uint32_t missed_updates_ = 0;
    const uint32_t miss_limit_;

  public:
    /**
     * @brief Starte mit dem Anfangswert 0 des gemeinsamen Zählers.
     * @param[in] miss_limit Anzahl gleicher Vergleiche bis zur Warnung (mindestens 1).
     */
    explicit CoreWatchdog(uint32_t miss_limit)
        : miss_limit_(miss_limit) {}

    /**
     * @brief Prüfe einen atomar gelesenen Zählerstand pro Schleifendurchlauf.
     * @param[in] heartbeat Aktueller Zähler von Core 1, auch nach Überlauf.
     * @return true ab dem Grenzvergleich bis zur nächsten Änderung.
     */
    bool observe(uint32_t heartbeat) {
        if (heartbeat != previous_heartbeat_) {
            previous_heartbeat_ = heartbeat;
            missed_updates_ = 0;
            return false;
        }
        // Bei dauerhaft stehendem Core darf kein Zählerüberlauf die Warnung löschen.
        if (missed_updates_ < miss_limit_)
            ++missed_updates_;
        return missed_updates_ == miss_limit_;
    }
};
} // namespace amr::control
