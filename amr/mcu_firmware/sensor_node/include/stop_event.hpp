#pragma once
#include <cstdint>

namespace amr::sensors {
// Sofort bei Aenderung, sonst zyklisch. Eine volle TX-Queue darf keinen
// Stopp verschlucken: bis zur Aufnahme in die Queue erneut versuchen.
struct Event {
    uint32_t last = 0;
    bool sent = false, value = false, pending_stop = false, overdue = false;
    // CAN: due kommt aus dem Sendeplan. Rueckgabe true: gesendet.
    template <class Send> bool publish(bool requested, bool due, Send send) {
        pending_stop |= requested && (!sent || !value);
        overdue |= due;
        const bool desired = requested || pending_stop;
        if ((!sent || desired != value || overdue) && send(desired)) {
            sent = true;
            value = desired;
            pending_stop = overdue = false;
            return true;
        }
        return false;
    }
    // micro-ROS: faellig, wenn period seit der letzten Sendung vergangen ist.
    template <class Send> void publish(uint32_t now, bool requested, uint32_t period, Send send) {
        if (publish(requested, now - last >= period, send))
            last = now;
    }
    // Der CAN-Neustart verwirft die TX-Queue: letzten Zustand sofort neu senden,
    // einen vielleicht verlorenen Stopp mindestens einmal wiederholen.
    void lost() {
        pending_stop |= sent && value;
        sent = false;
    }
};
} // namespace amr::sensors
