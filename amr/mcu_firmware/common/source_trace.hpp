/**
 * @file source_trace.hpp
 * @brief Markiere für IT-10 den Quellzyklus vor einem Sendeversuch (NFA-16/20).
 *
 * Nur im Messbuild mit AMR_IT10_TRACE. Je Pfad genau ein schreibender Task.
 * Die getrennten Puffer werden ausschließlich im angehaltenen Zustand gelesen.
 * Die Markierung bestätigt keinen Empfang und belegt keine Laufzeit.
 */
#pragma once

#include <cstdint>

namespace amr::trace {

/** @brief Verknüpfe einen Sendeversuch mit dem zugehörigen Quellwert. */
struct Sample {
    uint32_t sequence;     ///< Laufende Nummer im jeweiligen Puffer, ab eins.
    uint32_t source_cycle; ///< Quellsequenz oder Erfassungszeit in ms. Null ist ungültig.
    uint32_t frame_id;     ///< CAN-Kennung des Signals, auch für den Referenzpfad.
    float source_rad;      ///< Gierwinkel vor der Quaternionbildung für 0x131 und 0x201.
};

/** @brief Halte die letzten Sendeversuche ohne Ein-/Ausgabe im Echtzeitpfad fest. */
class Trace {
  public:
    static constexpr uint32_t capacity = 256; ///< Anzahl der Einträge je Pfad.
    volatile Sample samples[capacity]{};      ///< Ab Sequenz 257 wird der älteste Eintrag ersetzt.
    volatile uint32_t written = 0;            ///< Anzahl der vollständig geschriebenen Einträge.

    /**
     * @brief Speichere den Messschlüssel vor dem Transport. Kein Zugriff auf den Bus.
     * @param[in] frame_id CAN-ID des Quellsignals.
     * @param[in] source_cycle Auf beiden Pfaden unverändert übernommener Schlüssel.
     * @param[in] source_rad Direkter Gierwinkel in rad, für andere Signale unbenutzt.
     */
    void record(uint32_t frame_id, uint32_t source_cycle, float source_rad = 0.0F) {
        const uint32_t next = written + 1U;
        auto &slot = samples[written % capacity];
        slot.sequence = 0;
        slot.source_cycle = source_cycle;
        slot.frame_id = frame_id;
        slot.source_rad = source_rad;
        slot.sequence = next;
        written = next;
    }
};

#ifdef AMR_IT10_TRACE
inline Trace can_path;       ///< Sendeversuche über TWAI.
inline Trace reference_path; ///< Sendeversuche über micro-ROS.
#endif
} // namespace amr::trace
