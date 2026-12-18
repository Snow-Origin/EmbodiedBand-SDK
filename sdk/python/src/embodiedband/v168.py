"""Nominal XJ002 V1.68 conversion profile. No change to wire or CSV order."""
from math import radians

# Candidate S numbers in CH1..CH16 order. Validate against the assembled unit.
ELECTRODES = (16, 15, 14, 2, 4, 6, 8, 10, 12, 1, 3, 5, 7, 9, 11, 13)
_BY_S = tuple(ELECTRODES.index(s) for s in range(1, 17))


def by_electrode(row):
    """Return a copy of one channel row in S1..S16 order, for either hand."""
    if len(row) != 16:
        raise ValueError("Expected 16 EMG channels")
    return tuple(row[i] for i in _BY_S)


def emg_uv(code):
    """Nominal Viewer scale, 2.4 V reference, PGA 12. Input is one ADC code."""
    return code * (2.4e6 / (12 * (1 << 23)))


def imu_si(row):
    """One wire-order row to XYZ triples in m/s², rad/s and T, in device axes."""
    if len(row) != 9:
        raise ValueError("Expected 9 IMU components")
    return (tuple(x * 0.000488 * 9.80665 for x in row[:3]),
            tuple(radians(x * 0.14) for x in row[3:6]),
            tuple(x * 1.5e-7 for x in row[6:]))
