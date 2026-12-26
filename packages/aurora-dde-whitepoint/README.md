# aurora-dde-whitepoint

The white point of the screens follows the colour of the ambient light, on the
Treeland compositor of the Deepin desktop. Warm room light makes the screen
slightly warmer, so that white still looks white; daylight and darkness leave
it alone.

It is the Treeland counterpart of the ambient white point that Aurora Silicon
adds to KWin (`0001-nightlight-ambient-white-point.patch`) and to
gnome-settings-daemon, and it uses the same policy, so the desktops behave the
same.

## Requirements

| What | Why |
|---|---|
| A light sensor with a colour channel (`in_colortemp_input` in `/sys/bus/iio/devices/*`) | A sensor that only reports lux cannot tell warm light from cold light. The service does not claim such a sensor |
| Aurora's `iio-sensor-proxy` | It adds the `ColorTemperature` property to `net.hadess.SensorProxy` |
| A Treeland with `treeland_output_white_point_manager_v1` | The protocol the white point is handed over with (see below). Without it the service stays idle and does not touch the sensor |
| Outputs with a gamma LUT or a colour matrix | Same requirement as the night light |

## How it works

```
light sensor ── iio-sensor-proxy ── aurora-dde-whitepoint ── Treeland ── outputs
 lux, kelvin     LightLevel,          policy, fades           white point
                 ColorTemperature                              + night light
```

1. The service claims the light sensor (`ClaimLight`) and reads `LightLevel`
   (lux) and `ColorTemperature` (kelvin).
2. Every 0.5 s a reading goes through the policy (`src/ambientwhitepoint.cpp`):
   - follow half of the distance between the ambient light and 6500 K,
     measured in mired;
   - never warmer than 5000 K, never cooler than 6500 K;
   - no adaptation at 10 lux or less, full adaptation from 15 lux;
   - a 10 s median filter and a 2.5 mired deadband keep flicker and small
     wobbles off the screen;
   - a fade of 2 s when switched on or off and 5 s when the light changes,
     in steps of 0.05 s.
3. The result goes to Treeland as a *white point*: a second, transient colour
   temperature next to the one the Control Center sets. The policy is neutral
   at 6500 K and Treeland at 6600 K, so the value is shifted by that distance
   in mired (`src/whitepointmap.h`): 6500 K becomes "no white point", 5000 K
   becomes 5059 K.

## Night light

The service knows nothing about the night light, and does not need to.
Treeland shows, on each output, the warmer of the two values:

| Night light (Control Center) | Ambient white point | On the screen |
|---|---|---|
| off (6500 K or more) | none | neutral |
| off | 5600 K | 5600 K |
| 4000 K | 5600 K | 4000 K |
| 4000 K | none | 4000 K |

The white point is never saved and never reported as the colour temperature of
the output: the slider in the Control Center keeps showing what the user chose,
and the value comes back unchanged when the white point goes away. When the
service stops or crashes, Treeland drops the white point with the connection.

## Usage

The ambient white point is off by default. The user unit is enabled by a
preset and starts with the graphical session, but it stays idle until the
feature is turned on:

```
aurora-dde-whitepoint enable     # turn it on, for this user
aurora-dde-whitepoint status     # setting, sensor readings, white point in use
aurora-dde-whitepoint disable    # the screens fade back to neutral within 2 s
```

`enable` and `disable` write `~/.config/aurora-dde-whitepoint/config`
(`enabled=true` or `enabled=false`; off when the file is missing). The running
service picks the change up at once. While disabled it holds no claim on the
sensor.

To keep the service from starting at all:
`systemctl --user disable --now aurora-dde-whitepoint.service`.

`journalctl --user -u aurora-dde-whitepoint` shows what the service decided;
`aurora-dde-whitepoint run --verbose` logs every value it sends.

## The protocol

`protocol/treeland-output-white-point-unstable-v1.xml` describes
`treeland_output_white_point_manager_v1`: `set_temperature`, `unset`, and a
`state` event that says whether any output takes the white point into account.
It is not part of treeland-protocols yet; Treeland needs the patch
`aurora-0401-output-transient-white-point.patch` of aurora-silicon-dde, which
carries the same file.

The existing `treeland_output_picture_control_v2.set_color_temperature` is not
used on purpose: it is the night light setting itself. Writing the ambient
white point there would overwrite the user's choice, save it, and move the
slider in the Control Center.

## Building and testing

```
make
make check-policy     # the policy against Aurora's test vectors
make check-service    # the service against a mocked sensor and compositor
make install DESTDIR=...
```

`check-policy` needs a C++20 compiler only. `check-service` needs
python3-dbusmock, python3-dbus, dbus-daemon and wayland-server; it starts a
private bus, a mock `net.hadess.SensorProxy` and `tests/mock-compositor`, and
touches no real sensor or screen. The fades run in real time, so it takes
about a minute.

## Licence

GPL-2.0-or-later (`LICENSE`).

- `src/ambientwhitepoint.{h,cpp}` and `tests/ambient-test-vectors.h` come from
  the Aurora Silicon patch for KWin named above (aurora-silicon/fedora-aurora,
  `packages/kwin`, commit `0bc71283`), where they carry
  `SPDX-License-Identifier: GPL-2.0-or-later`. The policy is unchanged and the
  vector file is unmodified; the header of each file lists what was adapted.
  `tests/test_policy.cpp` is a port of the test of that patch.
- The protocol description is MIT (`LICENSE.MIT`), like treeland-protocols.
