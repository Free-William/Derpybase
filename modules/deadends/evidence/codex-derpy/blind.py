"""Independent decision probes using synthetic cases. Run with python3 blind.py."""
from itertools import product


def luminance(gray):
    x = gray / 255
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4


# Flat white panel over a grayscale ramp, normal sRGB compositing.
# Can a black/white mark behind it still be read at 3:1? Can text on it
# keep 4.5:1? These are separate jobs for a glass form.
for opacity in (.74, .50, .40):
    ramp = [round(opacity * 255 + (1 - opacity) * g) for g in range(256)]
    dark = luminance(min(ramp)) + .05
    print(opacity, len(set(ramp)), "levels, underlying contrast",
          round(1.05 / dark, 2), "black text", round(dark / .05, 2),
          "gray #666 text", round(dark / (luminance(102) + .05), 2))
    if opacity == .74:
        assert 1.05 / dark < 3 and dark / .05 >= 4.5
    if opacity == .40:
        assert 1.05 / dark >= 3 and dark / .05 < 4.5

# Rules as sets of permitted outputs. No implicit ranking of redactions.
full = frozenset(("raw", "masked"))
mask = frozenset(("masked",))
deny = frozenset()
for a, b in product((full, mask, deny), repeat=2):
    assert a & b == b & a
    assert (a & b) <= a and (a & b) <= b
print("9/9 strict intersections respect both binding rules")
# Synthetic contract: a default masks all columns except an explicitly
# designated public label. A separate mandatory deny can never be waived.
for mandatory in (full, deny):
    strict = mask & full & mandatory
    expected = full & mandatory
    print("public label, mandatory deny", mandatory == deny,
          "strict meets exception contract", strict == expected)
    assert (strict == expected) == (mandatory == deny)
