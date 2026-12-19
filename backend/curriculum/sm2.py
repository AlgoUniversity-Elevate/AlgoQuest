# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from math import ceil


def next_schedule(repetitions, interval, ease, quality):
    if type(quality) is not int or not 0 <= quality <= 5:
        raise ValueError("Quality must be an integer from 0 to 5")

    if quality < 3:
        repetitions = 0
        interval = 1
    else:
        repetitions += 1

        if repetitions == 1:
            interval = 1
        elif repetitions == 2:
            interval = 6
        else:
            interval = ceil(interval * ease)

    gap = 5 - quality
    change = 0.1 - gap * (0.08 + gap * 0.02)
    ease = max(1.3, round(ease + change, 2))

    return repetitions, interval, ease