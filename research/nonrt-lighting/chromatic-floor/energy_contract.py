#!/usr/bin/env python3
"""CPU arithmetic experiment, not a game or ground-truth lighting benchmark.

Reproduces the relevant RGB operations from the 48781ba ambient shader.
Compares a luminance lower bound and bounded tint as separate opt-in
candidate algorithms. Inputs are synthetic *linear* radiance; screenshots
are not interpreted as shader radiance or used to tune constants.
"""
import argparse
import json
import pathlib
import numpy as np

LUMA = np.array([.2126, .7152, .0722], dtype=np.float64)
EPS = 1e-10


def y(rgb):
    return np.asarray(rgb) @ LUMA


def div(a, b):
    return np.divide(a, b, out=np.zeros_like(a), where=b > EPS)


def legacy_tinted_fill(found, floor):
    missing = np.clip(1 - y(found) / np.maximum(y(floor), 1e-6), 0, 1)
    return .35 * np.maximum(found, floor) + .65 * (found + missing[..., None] * floor)


def luminance_fill(base, floor):
    """Exactly the missing luminance, retaining a valid existing RGB vector."""
    missing = np.maximum(y(floor) - y(base), 0.)
    return base + div(missing, y(floor))[..., None] * floor


def legacy_probe_limit(was, found, most=4.0):
    return np.minimum(was, found * min(most, 1.5))


def bounded_hue_probe_limit(was, found, most=4.0):
    """Preserve some source hue at the exact *old* output luminance.

    This avoids relaxing the old photometric cap. Individual channel values
    can differ; it is an opt-in experiment, not a replacement for artifact
    filtering or an assertion that the title's probe color is physically true.
    """
    old = legacy_probe_limit(was, found, most)
    chromatic = was * div(y(old), y(was))[..., None]
    return .35 * old + .65 * chromatic


def stable_miss_reflection(room, recent, share=.75):
    return np.ones_like(room) * (np.minimum(y(room), y(recent)) * share)[..., None]


def stable_tinted_miss(room, recent, share=.75):
    """A minimum-luma, soft ±25% tint bound.

    Room and recent must agree in normalized RGB; otherwise preserve the
    original neutral fallback. The mean chromaticity has unit luminance, so
    tinting does not increase brightness and cannot exceed the ratio bounds.
    """
    baseline = stable_miss_reflection(room, recent, share)
    yr, yt = y(room), y(recent)
    a, b = room / np.maximum(yr[..., None], EPS), recent / np.maximum(yt[..., None], EPS)
    difference = np.max(np.abs(a - b), axis=-1)
    agreement = np.clip(1 - difference / .5, 0, 1)
    adjustment = .5 * (a + b) - 1.
    max_delta = np.max(np.abs(adjustment), axis=-1)
    weight = np.minimum(.35 * agreement, .25 / np.maximum(max_delta, EPS))
    weight = np.where((yr > 1e-6) & (yt > 1e-6), weight, 0.)
    return baseline * (1. + weight[..., None] * adjustment)


def stats(values):
    return dict(mean=float(np.mean(values)), p50=float(np.quantile(values, .5)),
                p95=float(np.quantile(values, .95)), max=float(np.max(values)))


def run():
    rng = np.random.default_rng(20261226)
    n = 25000
    def colors():
        # Diverse energy levels and warm/cool/neutral RGB ratios; avoid
        # treating this artificial distribution as measurements of GTA.
        return np.exp(rng.uniform(-7., 1., (n, 1))) * rng.dirichlet([1.5]*3, size=n) * 3.
    found, floor, title, room, recent = colors(), colors(), colors(), colors(), colors()
    old_fill, new_fill = legacy_tinted_fill(found, floor), luminance_fill(found, floor)
    wanted = np.maximum(y(found), y(floor))
    assert np.allclose(y(new_fill), wanted, rtol=1e-10, atol=1e-10)
    already = y(found) >= y(floor)
    assert np.allclose(new_fill[already], found[already])
    assert np.all(y(old_fill) >= wanted - 1e-9)
    assert np.all(y(new_fill) <= y(old_fill) + 1e-9)
    old_cap, new_cap = legacy_probe_limit(title, old_fill), bounded_hue_probe_limit(title, old_fill)
    assert np.allclose(y(new_cap), y(old_cap), rtol=1e-10, atol=1e-10)
    # Test final merge independently using the same floor input.
    old_merge = np.maximum(old_cap, old_fill)
    new_merge = luminance_fill(old_cap, old_fill)
    merge_wanted = np.maximum(y(old_cap), y(old_fill))
    assert np.allclose(y(new_merge), merge_wanted, rtol=1e-10, atol=1e-10)
    assert np.all(y(new_merge) <= y(old_merge) + 1e-9)
    # Separate crossing chromatic sources so the final merge is not
    # trivially floor-dominated due to the cap.
    merge_input = colors()
    cross_old = np.maximum(merge_input, old_fill)
    cross_new = luminance_fill(merge_input, old_fill)
    assert np.allclose(y(cross_new), np.maximum(y(merge_input), y(old_fill)))
    assert np.all(y(cross_new) <= y(cross_old) + 1e-9)
    old_spec, new_spec = stable_miss_reflection(room, recent), stable_tinted_miss(room, recent)
    assert np.allclose(y(new_spec), y(old_spec), rtol=1e-10, atol=1e-10)
    tint = new_spec / np.maximum(old_spec, EPS)
    assert np.all((tint >= .75 - 1e-9) & (tint <= 1.25 + 1e-9))
    agreed_room = np.array([[.8, .32, .16], [.06, .18, .5], [.4, .4, .4]])
    agreed_recent = agreed_room * .8
    tint_agreed = stable_tinted_miss(agreed_room, agreed_recent) / stable_miss_reflection(agreed_room, agreed_recent)
    assert np.allclose(tint_agreed[2], 1.)
    assert tint_agreed[0,0] > 1 and tint_agreed[0,2] < 1
    assert tint_agreed[1,2] > 1 and tint_agreed[1,0] < 1
    disagreed = stable_tinted_miss(np.array([[1., 0., 0.]]), np.array([[0., 0., 1.]]))
    assert np.allclose(disagreed, stable_miss_reflection(np.array([[1., 0., 0.]]), np.array([[0., 0., 1.]])))
    # No evidence on a black source = black, not invented radiance.
    assert np.allclose(stable_tinted_miss(np.zeros((1,3)), np.ones((1,3))), 0.)
    return {
        "seed": 20261226, "synthetic_cases": n,
        "legacy_tinted_fill_luma_excess_fraction": stats(div(y(old_fill)-wanted,wanted)),
        "legacy_tint_alters_already_sufficient_rgb_fraction": float(np.mean(np.max(np.abs(old_fill[already]-found[already]),axis=-1)>1e-9)),
        "legacy_final_merge_luma_excess_fraction": stats(div(y(old_merge)-merge_wanted,merge_wanted)),
        "legacy_unconstrained_merge_luma_excess_fraction": stats(div(y(cross_old)-y(cross_new),y(cross_new))),
        "bounded_hue_max_abs_luma_difference": float(np.max(np.abs(y(old_cap)-y(new_cap)))),
        "stable_tint_max_abs_luma_difference": float(np.max(np.abs(y(new_spec)-y(old_spec)))),
        "stable_tint_non_neutral_fraction_independent_sources": float(np.mean(np.max(np.abs(tint-1),axis=-1)>1e-9)),
        "stable_tint_agreeing_warm_cool_neutral": tint_agreed.tolist(),
        "note": "CPU arithmetic contracts only. No screenshot matching, GPU timings, game integration or visual-quality claim."
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    text = json.dumps(run(), indent=2) + "\n"
    if args.out:
        args.out.write_text(text)
    print(text, end="")
