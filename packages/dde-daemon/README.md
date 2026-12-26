# dde-daemon

Spec and patches of `dde-daemon` as this project builds it. The
[overview](../../README.md#packages) says how the packages are put together
and how to build them.

## Aurora Silicon DDE changes

Packaged as `dde-daemon 6.3.2-1.aurora5`. Audio behind a PipeWire filter chain, such as the speaker protection chain of Apple Silicon laptops: the streams of the filter are left alone, and filter sinks and sources that have no card are listed and can be selected.

`aurora-0001` is proposed upstream as [linuxdeepin/dde-daemon#1368](https://github.com/linuxdeepin/dde-daemon/pull/1368).

### Patch100: [`aurora-0001-audio-do-not-move-filter-streams.patch`](aurora-0001-audio-do-not-move-filter-streams.patch)

**audio: do not move the streams of PipeWire filters**

When the default sink changes, moveSinkInputsToSink() moves every sink
input to it. With PipeWire the playback half of a filter (filter-chain,
loopback) is a sink input too, and it is linked to a fixed target by
whoever created the filter. Moving that stream rewires the filter: an
equalizer or speaker protection chain then plays into the newly
selected device, or into its own sink, and the device behind the filter
stays silent until the forced target is removed by hand.

### Patch101: [`aurora-0002-audio-expose-filter-sinks-without-card.patch`](aurora-0002-audio-expose-filter-sinks-without-card.patch)

**audio: expose filter sinks that have no card as output devices**

Output devices are presented as "card + port" pairs and are selected
with SetPort(cardId, portName), so a sink without a card is neither
listed nor selectable. That hides the sink of a PipeWire filter chain
that sits in front of the hardware, such as the speaker protection
chain of Apple Silicon laptops, which is the only supported way to
reach their internal speakers.

### Patch102: [`aurora-0003-audio-expose-filter-sources-without-card.patch`](aurora-0003-audio-expose-filter-sources-without-card.patch)

**audio: expose filter sources that have no card as input devices**

Do for sources what the previous change did for sinks: a source that is
the output side of a PipeWire filter and has no card, such as the
microphone behind the beamforming chain of Apple Silicon laptops, gets a
synthetic card with one always available input port, so it is listed
and can be selected.
