/**
 * @file ap10_mode.hpp
 * @brief Isoliertes IT-11-Modell für den Host ohne Verbindung zu einem Stellpfad.
 */
#pragma once

#include "config_drive.h"
#include <cstdint>
#include <optional>

/// @brief K5-Zielregeln auf virtueller MCU-Zeit.
namespace ap10 {
/// @brief Betriebsarten in der Reihenfolge von L1 § 13.
enum class Mode { serial_reference, can_shadow, can_primary, service, failsafe };

/// @brief Zur Auswertung zugelassener Befehlspfad.
enum class Source { none, serial, can };

/// @brief Beobachte SIA-11 bis SIA-13 und SIA-17 auf einer gemeinsamen Millisekundenuhr.
class ModeModel {
  public:
    /**
     * @brief Beginne jedes Szenario ohne Befehl und ohne Kantenmeldung.
     * @param[in] initial Bereits bestätigter Modus zu Versuchsbeginn.
     */
    explicit ModeModel(Mode initial)
        : mode_(initial) {}

    /// @brief Lies den Zustand nach dem letzten Ereignis.
    /// @return Bestätigter oder durch eine Sperre erzwungener Modus.
    Mode mode() const { return mode_; }

    /**
     * @brief Verarbeite 0x120 einschließlich kurzer Sperren zwischen zwei Takten.
     * @param[in] length_bytes Länge der empfangenen Nutzdaten in Byte.
     * @param[in] code Nur das einzelne Nullbyte meldet freie Fahrt.
     * @param[in] now_ms Lokale Empfangszeit in ms.
     */
    void receive_cliff(std::uint8_t length_bytes, std::uint8_t code, std::uint32_t now_ms) {
        last_cliff_ms_ = now_ms;
        cliff_stop_ = length_bytes != 1 || code != 0;
        if (cliff_stop_)
            latch();
    }

    /**
     * @brief Erfasse die beiden Schutzsignale als vollständige Momentaufnahme.
     * @param[in] emergency Aktueller Notstopp.
     * @param[in] battery Aktuelle Batterieabschaltung.
     * @note Die Rücknahme beider Signale allein entriegelt nicht.
     */
    void set_interlocks(bool emergency, bool battery) {
        inhibited_ = emergency || battery;
        if (inhibited_)
            latch();
    }

    /**
     * @brief Übernehme nur ausdrücklich bestätigte Übergänge und verwerfe den alten Befehl.
     * @param[in] target Angeforderter Zielmodus.
     * @param[in] confirmed Bestätigung für genau diese Anforderung.
     * @param[in] stationary Beobachteter Stillstand beider Räder.
     * @param[in] now_ms Lokaler Zeitpunkt der Entscheidung in ms.
     * @return Wahr bei übernommenem Wechsel.
     */
    bool request(Mode target, bool confirmed, bool stationary, std::uint32_t now_ms) {
        const Mode previous = mode_;
        source(now_ms);
        if (previous != mode_ || !confirmed || fault(now_ms))
            return false;
        const bool service = (mode_ == Mode::service && target == Mode::serial_reference) ||
                             (mode_ == Mode::serial_reference && target == Mode::service);
        const bool neighbor = (mode_ == Mode::can_shadow &&
                               (target == Mode::serial_reference || target == Mode::can_primary)) ||
                              ((mode_ == Mode::serial_reference || mode_ == Mode::can_primary) &&
                               target == Mode::can_shadow);
        const bool unlock = mode_ == Mode::failsafe && selected(target) != Source::none;
        if (!(neighbor || unlock || (service && stationary)))
            return false;
        mode_ = target;
        last_valid_command_ms_.reset();
        return true;
    }

    /**
     * @brief Erfasse einen bereits validierten Befehl einschließlich eines gültigen Nullwerts.
     * @param[in] origin Empfangsweg des Befehls.
     * @param[in] now_ms Lokale Empfangszeit in ms.
     * @note Eine Fremdquelle oder ein gesperrter Modus erneuert keine Frist.
     */
    void receive(Source origin, std::uint32_t now_ms) {
        if (origin != Source::none && origin == selected(mode_) && !fault(now_ms) &&
            (mode_ != Mode::can_primary || last_cliff_ms_.has_value()))
            last_valid_command_ms_ = now_ms;
    }

    /**
     * @brief Prüfe beim Regeltakt die Fristen und verriegele ab Erreichen der Grenze.
     * @param[in] now_ms Monotone MCU-Zeit in ms modulo 2^32, Abstand unter einer Periode.
     * @return Wirksamer Pfad oder keine Quelle. Keine Aussage über die Motor-PWM.
     */
    Source source(std::uint32_t now_ms) {
        if (fault(now_ms))
            latch();
        if (!last_valid_command_ms_)
            return Source::none;
        const auto command_timeout_ms =
            mode_ == Mode::can_primary ? 300U : amr::timing::failsafe_timeout_ms;
        if (now_ms - *last_valid_command_ms_ >= command_timeout_ms)
            latch();
        return selected(mode_);
    }

  private:
    Mode mode_;
    std::optional<std::uint32_t> last_valid_command_ms_;
    std::optional<std::uint32_t> last_cliff_ms_;
    bool cliff_stop_ = false;
    bool inhibited_ = false;

    static Source selected(Mode mode) {
        if (mode == Mode::serial_reference || mode == Mode::can_shadow)
            return Source::serial;
        return mode == Mode::can_primary ? Source::can : Source::none;
    }

    bool fault(std::uint32_t now_ms) const {
        return inhibited_ || cliff_stop_ ||
               (last_cliff_ms_ && now_ms - *last_cliff_ms_ >= amr::timing::cliff_timeout_ms);
    }

    void latch() {
        if (selected(mode_) != Source::none)
            mode_ = Mode::failsafe;
        last_valid_command_ms_.reset();
    }
};
} // namespace ap10
