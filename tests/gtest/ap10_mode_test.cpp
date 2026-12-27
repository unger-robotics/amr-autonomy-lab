/**
 * @file ap10_mode_test.cpp
 * @brief Vergleiche den AP10-Prüfling mit den Übergängen und Fristen aus AP03.
 */
#include "ap10_mode.hpp"
#include <gtest/gtest.h>
#include <limits>

namespace {
using namespace ap10;
constexpr Mode modes[] = {Mode::serial_reference, Mode::can_shadow, Mode::can_primary,
                          Mode::service, Mode::failsafe};

TEST(Ap10Mode, checks_all_transitions_against_ap03) {
    // Zeilen sind Ausgangsmodi, Spalten die Ziele. SERVICE erfordert zusätzlich Stillstand.
    constexpr bool allowed[5][5] = {{false, true, false, true, false},
                                    {true, false, true, false, false},
                                    {false, true, false, false, false},
                                    {true, false, false, false, false},
                                    {true, true, true, false, false}};
    for (auto from : modes)
        for (auto to : modes)
            for (bool confirmed : {false, true})
                for (bool stationary : {false, true}) {
                    ModeModel model(from);
                    model.receive_cliff(1, 0, 0);
                    const bool service = from == Mode::service || to == Mode::service;
                    const bool expected = allowed[static_cast<int>(from)][static_cast<int>(to)] &&
                                          confirmed && (!service || stationary);
                    EXPECT_EQ(model.request(to, confirmed, stationary, 0), expected);
                    EXPECT_EQ(model.mode(), expected ? to : from);
                }
}

TEST(Ap10Mode, selects_only_the_confirmed_source) {
    for (auto mode : modes) {
        for (bool serial : {false, true})
            for (bool can : {false, true}) {
                ModeModel model(mode);
                model.receive_cliff(1, 0, 0);
                if (serial)
                    model.receive(Source::serial, 0);
                if (can)
                    model.receive(Source::can, 0);
                Source expected = Source::none;
                if (serial && (mode == Mode::serial_reference || mode == Mode::can_shadow))
                    expected = Source::serial;
                if (can && mode == Mode::can_primary)
                    expected = Source::can;
                EXPECT_EQ(model.source(0), expected);
            }
    }
}

TEST(Ap10Mode, command_timeout_survives_rollover_and_foreign_input) {
    for (auto mode : {Mode::serial_reference, Mode::can_shadow, Mode::can_primary}) {
        const bool primary = mode == Mode::can_primary;
        const Source active = primary ? Source::can : Source::serial;
        const auto start_ms = std::numeric_limits<std::uint32_t>::max() - 150U;
        const auto timeout_ms = primary ? 300U : 500U;
        for (unsigned phase_ms = 0; phase_ms < 10; ++phase_ms) {
            ModeModel model(mode);
            model.receive_cliff(1, 0, start_ms);
            model.receive(active, start_ms);
            for (unsigned age_ms = phase_ms; age_ms <= timeout_ms + 10; age_ms += 10) {
                const auto now_ms = start_ms + age_ms;
                model.receive_cliff(1, 0, now_ms);
                model.receive(primary ? Source::serial : Source::can, now_ms);
                EXPECT_EQ(model.source(now_ms), age_ms < timeout_ms ? active : Source::none);
            }
            EXPECT_EQ(model.mode(), Mode::failsafe);
        }
    }
}

TEST(Ap10Mode, first_clearance_and_loss_are_distinct) {
    for (auto mode : {Mode::serial_reference, Mode::can_shadow, Mode::can_primary}) {
        ModeModel model(mode);
        const auto active = mode == Mode::can_primary ? Source::can : Source::serial;
        model.receive(active, 0);
        EXPECT_EQ(model.source(0), mode == Mode::can_primary ? Source::none : active);
        model.receive_cliff(1, 0, 1);
        model.receive(active, 1);
        EXPECT_EQ(model.source(200), active);
        EXPECT_EQ(model.source(201), Source::none);
        EXPECT_EQ(model.mode(), Mode::failsafe);
        EXPECT_FALSE(model.request(mode, true, true, 201));
        model.receive_cliff(1, 0, 202);
        EXPECT_EQ(model.source(202), Source::none);
    }
}

TEST(Ap10Mode, malformed_or_positive_cliff_latches_even_between_ticks) {
    for (auto length_bytes : {0, 1, 2}) {
        ModeModel model(Mode::can_primary);
        model.receive_cliff(1, 0, 0);
        model.receive(Source::can, 0);
        model.receive_cliff(length_bytes, length_bytes == 1 ? 1 : 0, 1);
        EXPECT_FALSE(model.request(Mode::can_primary, true, true, 2));
        model.receive_cliff(1, 0, 3);
        EXPECT_EQ(model.source(10), Source::none);
        EXPECT_EQ(model.mode(), Mode::failsafe);
    }
}

TEST(Ap10Mode, stop_requires_clearance_confirmation_and_fresh_command) {
    for (auto mode : {Mode::serial_reference, Mode::can_shadow, Mode::can_primary}) {
        for (bool emergency : {false, true}) {
            ModeModel model(mode);
            auto active = mode == Mode::can_primary ? Source::can : Source::serial;
            model.receive_cliff(1, 0, 0);
            model.receive(active, 0);
            ASSERT_EQ(model.source(0), active);
            model.set_interlocks(emergency, !emergency);
            EXPECT_EQ(model.source(1), Source::none);
            EXPECT_FALSE(model.request(mode, true, true, 2));
            model.receive(active, 3);
            model.set_interlocks(false, false);
            EXPECT_FALSE(model.request(mode, false, true, 4));
            EXPECT_TRUE(model.request(mode, true, true, 5));
            EXPECT_EQ(model.source(6), Source::none);
            model.receive(active, 7);
            EXPECT_EQ(model.source(7), active);
        }
    }
}

TEST(Ap10Mode, transition_discards_previous_input_and_cyclic_commands_renew_deadline) {
    ModeModel model(Mode::can_shadow);
    model.receive_cliff(1, 0, 0);
    model.receive(Source::serial, 1);
    EXPECT_FALSE(model.request(Mode::can_primary, false, true, 2));
    EXPECT_EQ(model.source(2), Source::serial);
    EXPECT_TRUE(model.request(Mode::can_primary, true, true, 3));
    EXPECT_EQ(model.source(3), Source::none);
    // Ein gültiger Nullbefehl hat dieselbe Transportgültigkeit wie ein Fahrbefehl.
    for (unsigned now_ms = 20; now_ms <= 600; now_ms += 20) {
        model.receive_cliff(1, 0, now_ms);
        model.receive(Source::can, now_ms);
        EXPECT_EQ(model.source(now_ms), Source::can);
    }
}
TEST(Ap10Mode, pending_timeout_takes_precedence_over_mode_request) {
    ModeModel model(Mode::can_primary);
    model.receive_cliff(1, 0, 0);
    model.receive(Source::can, 0);
    model.receive_cliff(1, 0, 150);
    model.receive_cliff(1, 0, 290);
    ASSERT_EQ(model.source(299), Source::can);
    EXPECT_FALSE(model.request(Mode::can_shadow, true, true, 300));
    model.receive(Source::serial, 301);
    EXPECT_EQ(model.mode(), Mode::failsafe);
    EXPECT_EQ(model.source(301), Source::none);
}

TEST(Ap10Mode, primary_discards_commands_before_first_clearance) {
    ModeModel model(Mode::can_primary);
    model.receive(Source::can, 10);
    EXPECT_EQ(model.source(10), Source::none);
    model.receive_cliff(1, 0, 11);
    EXPECT_EQ(model.source(12), Source::none);
    model.receive(Source::can, 13);
    EXPECT_EQ(model.source(14), Source::can);
}
} // namespace
