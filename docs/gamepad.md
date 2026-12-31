# Controller tiles: how a press reaches the game

`bin/gamepad.py`, checked on 2026-12-31 against InputPlumber 0.83.0 and the `rsinput` kernel driver shipped by Armada.

**Path.** Bottom screen (user) → `/run/omnithor-pad.sock` → OmniThor's root service → `write()` on the physical controller's `/dev/input/eventN` → InputPlumber → Steam → game. The kernel hands an event written to an evdev node to every reader of that node, even one holding an exclusive grab through it. The socket belongs to the user, mode 0600, and accepts controller buttons and axes only.

**Why not `SendEvent`.** `CompositeDevice.SendEvent` ends in `blocking_send()` inside a tokio task, which panics. The caller gets no reply, only a timeout. `SendButtonChord` works but presses and releases at once: it is only used for L4, L5, R4 and R5, which the Thor does not have.

**Finding it.** By `phys` (`rsinput…`), never by bus: Armada's device tree declares `gamepad-bus = <0x0003>` (USB) for a controller that is soldered on.

**Buttons.** `rsinput` reports a button only when it changes, so a written press lasts until it is written back.

**Sticks and triggers.** `rsinput` reports them in every packet, which would overwrite the written value within milliseconds. While a tile holds an axis, its `fuzz` (`EVIOCSABS`) is set wider than the axis, and the kernel then drops the real stick's reports. It is restored on release, when the bottom screen stops, one second after the last request, and at the next start if the service had been killed.

**Listening, for macros.** The root service reads the same node and translates it into tile actions. To keep the game out, it takes the node with `EVIOCGRAB`, which works because Armada's InputPlumber shares it; the kernel lets go as soon as the file is closed, even if the service is killed. It waits for every button to be up before taking or giving back, and stops if the bottom screen has not renewed its request for four seconds.

**Tested** in a virtual machine (Linux 7.0) with a `uinput` device that behaves like `rsinput`, with a shared and an exclusive reader: presses arrive within about 5 ms, last as long as asked, and a held stick shows no wrong value while the real one keeps reporting.
