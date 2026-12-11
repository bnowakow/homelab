# Keychron Q1 Pro – ATEN KVM compatibility

## Status

RESOLVED — 2026-12-12

## Hardware

- Keychron Q1 Pro ISO RGB Knob
- ATEN KVM
- QMK firmware with VIA configuration

## Symptoms

- Keyboard works correctly when connected directly
  to the MacBook.
- Characters are missing during normal typing when
  connected through the ATEN KVM.

## Likely root cause

Incompatibility between NKRO (N-key rollover)
and ATEN's USB HID keyboard emulation.

## Solution

Disable NKRO and use 6KRO instead.

1. Connect the keyboard directly to the MacBook.
2. Open https://usevia.app/
3. Authorize the keyboard.
4. Open Keymap.
5. Select the Mac Fn layer (layer 1).
6. Assign "Toggle NKRO" from the Special category
   to an unused key.
7. Press the assigned keyboard shortcut.
8. Verify that only six simultaneous regular
   keys are registered.
9. Reconnect the keyboard through the ATEN KVM.
10. Verify that no characters are missing.

## Verification

https://keyboardtester.dev/n-key-rollover-test

Press eight regular keys simultaneously:

- 8 registered keys: NKRO enabled.
- Maximum 6 registered keys: 6KRO mode.

VIA does not display the current NKRO state.

## Ansible considerations

After restoring VIA keyboard configuration or
updating keyboard firmware, verify that NKRO
is still disabled.

Restoring the VIA keymap does not necessarily
restore the active NKRO state.

Persistence across power cycles has not been
verified.

## Alternative solutions

If the problem returns despite disabling NKRO:

- Disable keyboard emulation on the ATEN KVM.
- Connect the keyboard to the KVM's USB peripheral
  port instead of the dedicated keyboard port.

The exact ATEN model and its emulation commands
have not been documented.

## Result

Disabling NKRO resolved the missing-character
problem. No firmware modification was necessary.
