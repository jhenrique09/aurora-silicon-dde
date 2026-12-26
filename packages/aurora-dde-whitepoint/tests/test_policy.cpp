/*
    Tests of the ambient white point policy.

    Ported from the Aurora Silicon patch for KWin,
    0001-nightlight-ambient-white-point.patch,
    src/plugins/nightlight/autotests/ambientpolicytest.cpp: the same checks
    against the same vectors, without QTest. compose() went away with
    composeTemperature(); whitePointMapping() is new.

    SPDX-License-Identifier: GPL-2.0-or-later
*/
#include "../src/ambientwhitepoint.h"
#include "../src/whitepointmap.h"
#include "ambient-test-vectors.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>

using namespace AmbientWhitePoint;

static int failures = 0;

#define VERIFY(condition) \
    do { \
        if (!(condition)) { \
            std::fprintf(stderr, "%s:%d: check failed: %s\n", __FILE__, __LINE__, #condition); \
            failures++; \
            return; \
        } \
    } while (0)

#define VERIFY2(condition, ...) \
    do { \
        if (!(condition)) { \
            std::fprintf(stderr, "%s:%d: check failed: %s: ", __FILE__, __LINE__, #condition); \
            std::fprintf(stderr, __VA_ARGS__); \
            std::fprintf(stderr, "\n"); \
            failures++; \
            return; \
        } \
    } while (0)

static void targets()
{
    const AmbientModel model;
    for (const AmbientTargetVector &v : ambient_target_vectors) {
        const double kelvin = 1e6 / AmbientPolicy::targetMired(model, v.valid, v.lux, v.kelvin);
        VERIFY2(std::abs(kelvin - v.expect_k) < 1e-3, "%g lux %g K gave %f K, expected %f K",
                v.lux, v.kelvin, kelvin, v.expect_k);
    }
}

static void trajectory()
{
    AmbientPolicy policy;
    size_t tick = 0;
    for (const AmbientTickRun &run : ambient_tick_runs) {
        for (int i = 0; i < run.count; i++, tick++) {
            const double kelvin = policy.tick(run.releasing, run.valid, run.lux, run.kelvin);
            VERIFY(tick < std::size(ambient_tick_expect_k));
            VERIFY2(std::abs(kelvin - ambient_tick_expect_k[tick]) < 1e-3,
                    "tick %zu gave %f K, expected %f K", tick, kelvin, ambient_tick_expect_k[tick]);
        }
    }
    VERIFY(tick == std::size(ambient_tick_expect_k));
    VERIFY(policy.isNeutral());
}

static void limits()
{
    const AmbientModel model;
    const double swing = 1e6 / model.warmestK - 1e6 / model.coolestK;
    AmbientPolicy policy(model);
    double previous = 6500;
    for (int i = 0; i < 2000; i++) {
        const double lux = (i * 7919) % 3000;
        const double kelvin = 1000 + (i * 104729) % 15000;
        policy.sample(false, true, lux, kelvin);
        for (int step = 0; step < 10; step++) {
            const double out = policy.advance(AmbientPolicy::stepSeconds);
            VERIFY(out >= model.warmestK - 1e-6);
            VERIFY(out <= model.coolestK + 1e-6);
            VERIFY(std::abs(1e6 / out - 1e6 / previous) <= 1.9 * swing * AmbientPolicy::stepSeconds / model.toggleRampSeconds + 1e-9);
            previous = out;
        }
    }
}

static int fadeSteps(AmbientPolicy &policy)
{
    int steps = 0;
    while (!policy.isSettled()) {
        policy.advance(AmbientPolicy::stepSeconds);
        steps++;
    }
    return steps;
}

static void ramp()
{
    const AmbientModel model;
    const int toggleSteps = int(std::round(model.toggleRampSeconds / AmbientPolicy::stepSeconds));
    const int ambientSteps = int(std::round(model.ambientRampSeconds / AmbientPolicy::stepSeconds));
    const double n = 1e6 / 6500;
    const double w = 1e6 / 5000;

    // The fade shape passes through its three quartiles and is monotonic.
    VERIFY(std::abs(AmbientPolicy::ease(0.25) - 0.25033) < 1e-9);
    VERIFY(std::abs(AmbientPolicy::ease(0.5) - 0.66672) < 1e-9);
    VERIFY(std::abs(AmbientPolicy::ease(0.75) - 0.91656) < 1e-9);
    for (int i = 0; i < 200; i++) {
        VERIFY(AmbientPolicy::ease(i / 200.0) <= AmbientPolicy::ease((i + 1) / 200.0));
    }

    // Switching on fades over the 2 s toggle time along that shape.
    AmbientPolicy policy(model);
    policy.sample(false, true, 300, 3000);
    VERIFY(!policy.isSettled());
    int steps = 0;
    while (!policy.isSettled()) {
        const double out = policy.advance(AmbientPolicy::stepSeconds);
        steps++;
        const double expected = n + (w - n) * AmbientPolicy::ease(std::min(steps * AmbientPolicy::stepSeconds / model.toggleRampSeconds, 1.0));
        VERIFY(std::abs(1e6 / out - expected) < 1e-6);
    }
    VERIFY(steps == toggleSteps);
    VERIFY(std::abs(policy.kelvin() - 5000) < 1e-6);

    // A move of the ambient target afterwards takes the 5 s ambient fade.
    for (int i = 0; i < 40; i++) {
        policy.sample(false, true, 300, 6000);
    }
    VERIFY(!policy.isSettled());
    steps = fadeSteps(policy);
    VERIFY(steps <= ambientSteps);
    VERIFY(steps > toggleSteps);

    // Switching off returns to neutral in the toggle time.
    policy.sample(true, true, 300, 3000);
    VERIFY(fadeSteps(policy) == toggleSteps);
    VERIFY(policy.isNeutral());
}

// Only a light sensor with the in_colortemp_input channel counts; a lux-only
// one, or none, does not.
static void colorChannel()
{
    namespace fs = std::filesystem;
    char pattern[] = "/tmp/whitepoint-test-XXXXXX";
    VERIFY(mkdtemp(pattern) != nullptr);
    const fs::path dir(pattern);
    const auto touch = [&dir](const char *name) {
        std::ofstream file(dir / name);
        return file.good();
    };

    VERIFY(!ambientColorChannelPresent((dir / "missing").string()));
    VERIFY(!ambientColorChannelPresent(dir.string()));

    VERIFY(fs::create_directory(dir / "iio:device0"));
    VERIFY(touch("iio:device0/in_illuminance_input"));
    VERIFY(!ambientColorChannelPresent(dir.string()));

    VERIFY(fs::create_directory(dir / "iio:device1"));
    VERIFY(touch("iio:device1/in_illuminance_input"));
    VERIFY(touch("iio:device1/in_colortemp_input"));
    VERIFY(ambientColorChannelPresent(dir.string()));

    VERIFY(fs::remove(dir / "iio:device1/in_colortemp_input"));
    VERIFY(!ambientColorChannelPresent(dir.string()));

    fs::remove_all(dir);
}

// The policy is neutral at 6500 K, Treeland at 6600 K. The mapping keeps the
// distance from neutral, in mired.
static void whitePointMapping()
{
    const AmbientModel model;
    VERIFY(compositorKelvin(model.neutralK) == compositorNeutralK);
    const double shift = 1e6 / 5000 - 1e6 / 6500;
    const int warmest = compositorKelvin(model.warmestK);
    VERIFY(std::abs((1e6 / warmest - 1e6 / compositorNeutralK) - shift) < 0.05);
    VERIFY(warmest == 5059);
    int previous = 0;
    for (double kelvin = model.warmestK; kelvin <= model.coolestK; kelvin += 1) {
        const int out = compositorKelvin(kelvin);
        VERIFY(out >= previous);
        VERIFY(out >= 1000 && out <= compositorNeutralK);
        previous = out;
    }
}

int main()
{
    targets();
    trajectory();
    limits();
    ramp();
    colorChannel();
    whitePointMapping();
    if (failures) {
        std::fprintf(stderr, "%d test(s) failed\n", failures);
        return 1;
    }
    std::puts("all policy tests passed");
    return 0;
}
