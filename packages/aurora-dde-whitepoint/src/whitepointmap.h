// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <algorithm>
#include <cmath>

// The policy works around a neutral white of 6500 K, where it asks for no
// change at all. Treeland's color temperature scale is neutral at 6600 K
// (its default, the only value with unit gains on every channel), and 6500 K
// there is already a slight tint. The white point sent to the compositor
// therefore keeps the policy's distance from neutral, in mired, measured from
// Treeland's neutral point: 6500 K becomes 6600 K, 5000 K becomes 5059 K.
inline constexpr int compositorNeutralK = 6600;
inline constexpr double policyNeutralK = 6500;

inline int compositorKelvin(double policyKelvin)
{
    const double mired = 1e6 / policyKelvin - 1e6 / policyNeutralK + 1e6 / compositorNeutralK;
    const double kelvin = std::round(1e6 / mired);
    return int(std::clamp(kelvin, 1000.0, double(compositorNeutralK)));
}
