# deepin-system-monitor

Spec and patches of `deepin-system-monitor` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `deepin-system-monitor 6.5.53-1.aurora4`. A Sensors page (hwmon chips and the Apple AGX GPU) and the CPU temperature on the CPU page.

### Patch1: [`aurora-0001-sensors-show-hardware-sensors-and-cpu-temperature.patch`](aurora-0001-sensors-show-hardware-sensors-and-cpu-temperature.patch)

**sensors: show hardware sensors and the CPU temperature**

The monitor shows no temperature, fan speed or power figure, on any
machine.

### Patch2: [`aurora-0002-translations-pt_BR-for-the-sensors-page.patch`](aurora-0002-translations-pt_BR-for-the-sensors-page.patch)

**translations: pt_BR for the sensors page**

Brazilian Portuguese for the strings of the Sensors page and of the
temperature row of the CPU page.  Not meant for upstream, whose
translations come from Transifex.
