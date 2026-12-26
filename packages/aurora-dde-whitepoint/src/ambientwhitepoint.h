/*
    Ambient white point policy.

    Taken from the Aurora Silicon patch for KWin,
    0001-nightlight-ambient-white-point.patch (aurora-silicon/fedora-aurora,
    packages/kwin, commit 0bc71283), files
    src/plugins/nightlight/ambientwhitepoint.{h,cpp}. The policy is unchanged,
    so that this service and KWin behave the same; tests/ambient-test-vectors.h
    is the unmodified vector file of that patch and pins the behaviour.

    Changes: Qt types replaced by the standard library, namespace renamed,
    composeTemperature() dropped (Treeland composes the white point with the
    night light itself).

    SPDX-License-Identifier: GPL-2.0-or-later
*/
#pragma once

#include <array>
#include <string>

namespace AmbientWhitePoint
{

/**
 * Ambient white point policy: maps the ambient light's correlated colour
 * temperature and illuminance to a display white point, expressed as a
 * colour temperature.
 *
 * Aurora's KWin and gnome-settings-daemon carry the same model with the same
 * constants and test vectors, so the desktops behave the same.
 */
struct AmbientModel
{
    double neutralK = 6500; // display native white, identity output
    double warmestK = 5000; // never warmer than this
    double coolestK = 6500; // never cooler than this
    double strength = 0.5; // fraction of the ambient shift followed, in mired
    double luxLow = 10; // at or below this, no adaptation
    double luxFull = 15; // at or above this, full strength
    double minValidK = 1500; // sensor readings outside are ignored
    double maxValidK = 20000;
    double windowSeconds = 10; // median filter window
    double deadbandMired = 2.5; // ignore target changes smaller than this
    double toggleRampSeconds = 2.0; // fade when switched on or off
    double ambientRampSeconds = 5.0; // fade when the ambient target moves
};

class AmbientPolicy
{
public:
    static constexpr double tickSeconds = 0.5; // sensor sampling interval
    static constexpr double stepSeconds = 0.05; // ramp update interval
    static constexpr int maxSamples = 64;

    explicit AmbientPolicy(const AmbientModel &model = AmbientModel());

    /**
     * Instantaneous target, in mired, for one sensor reading. Invalid input
     * gives the neutral point.
     */
    static double targetMired(const AmbientModel &model, bool valid, double lux, double kelvin);

    /**
     * The fade shape, 0 to 1 over normalised time 0 to 1.
     */
    static double ease(double x);

    /**
     * Forgets all samples and jumps to neutral.
     */
    void reset();

    /**
     * Takes one sensor sample (every tickSeconds) and starts a ramp to a new
     * target when it moves. When releasing, the target is neutral and the
     * sensor is ignored.
     */
    void sample(bool releasing, bool valid, double lux, double colorTemperature);

    /**
     * Moves along the current ramp. Returns the white point in kelvin.
     */
    double advance(double seconds);

    /**
     * A sample followed by a whole sampling interval of ramp.
     */
    double tick(bool releasing, bool valid, double lux, double colorTemperature);

    double kelvin() const;
    bool isNeutral() const;
    bool isSettled() const;

private:
    double median() const;

    AmbientModel m_model;
    std::array<double, maxSamples> m_samples{};
    int m_sampleCount = 0;
    int m_nextSample = 0;
    int m_window = 1;
    double m_heldMired = 0;
    double m_currentMired = 0;
    double m_rampFrom = 0;
    double m_rampTo = 0;
    double m_rampElapsed = 0;
    double m_rampDuration = 0;
    bool m_haveTarget = false;
};

/**
 * Returns @c true if a light sensor reports the colour of the light: an IIO
 * device under @p iioDevicesDir has the in_colortemp_input channel, which is
 * what iio-sensor-proxy reads. iio-sensor-proxy only reads the colour
 * temperature while the sensor is claimed, so this tells whether claiming it
 * is of any use.
 */
bool ambientColorChannelPresent(const std::string &iioDevicesDir = "/sys/bus/iio/devices");

} // namespace AmbientWhitePoint
