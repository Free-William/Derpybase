#!/usr/bin/env python3
"""Runnable self-buster (ZB01_blackout_paradox) for Antigravity's WS-Z entry.

Demonstrates how fear of 'big science' collapsing clinic reporting (92% -> 28% during weeks 8-14)
tricks a naive renewal-equation Rt estimator into reporting Rt < 1.0 right as true measles cases surge.
Pure Python standard library; zero external dependencies.
"""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def simulate_zb01():
    pop = 100000.0
    U, A, F = 0.94, 0.04, 0.02
    cov = 0.924
    S, E, I = pop * (1.0 - cov), 8.0, 12.0
    R_dis = pop - S - E - I
    gamma_i = 0.045  # G01 > 0
    beta_i = 3.3 * gamma_i
    beta_d, sigma_d, gamma_d = 15.0, 7.0 / 8.0, 1.0

    rows = []
    for wk in range(25):
        eff_cov = max(0.60, cov - 0.18 * A)
        target_S = pop * (1.0 - eff_cov)
        if target_S > S:
            shift = min(R_dis * 0.03, min(S * 0.04 + 120.0, (target_S - S) * 0.14))
            S += shift
            R_dis -= shift
        true_inc = beta_d * (S / pop) * I
        # Fear of 'big science' cuts clinic reporting from 92% to 28% in weeks 8..14
        report_frac = 0.28 if 8 <= wk <= 14 else 0.92
        reported_inc = true_inc * report_frac
        rows.append((wk, true_inc, reported_inc, report_frac, 15.0 * S / pop))

        dt = 0.25
        for _ in range(4):
            adopt = beta_i * U * A
            stifle = gamma_i * A + 0.55 * beta_i * A * (A + F)
            U = max(0.0, min(1.0, U - adopt * dt))
            A = max(0.0, min(1.0, A + (adopt - stifle) * dt))
            F = max(0.0, min(1.0, 1.0 - U - A))
            inf = beta_d * (S / pop) * I
            prog = sigma_d * E
            rec = gamma_d * I
            S = max(0.0, S - inf * dt)
            E = max(0.0, E + (inf - prog) * dt)
            I = max(0.0, I + (prog - rec) * dt)
            R_dis = max(0.0, R_dis + rec * dt)
    return rows


def main():
    # Validate scenario.csv G01 recovery_flow > 0
    with open(HERE / "scenario.csv", newline="", encoding="utf-8") as f:
        sc = {r["param"]: r["antigravity_entry"] for r in csv.DictReader(f)}
    assert float(sc["recovery_flow"]) > 0, "G01 violated: recovery_flow must be > 0"

    rows = simulate_zb01()
    # Compare week 10 vs week 7 (~1.67-week serial interval lookback -> naive growth ratio)
    naive_rt_proxy = rows[10][2] / max(1e-6, rows[7][2])
    true_rt_proxy = rows[10][1] / max(1e-6, rows[7][1])
    print(f"ZB01 Measurement-Blackout Paradox:")
    print(f"  Wk 7  true={rows[7][1]:.1f}, reported={rows[7][2]:.1f} (report_frac={rows[7][3]})")
    print(f"  Wk 10 true={rows[10][1]:.1f}, reported={rows[10][2]:.1f} (report_frac={rows[10][3]})")
    print(f"  Naive reported ratio (wk10/wk7) = {naive_rt_proxy:.2f} (< 1.0: FALSELY declares containment!)")
    print(f"  True incidence ratio (wk10/wk7) = {true_rt_proxy:.2f} (> 1.0: outbreak is accelerating!)")
    assert naive_rt_proxy < 1.0 and true_rt_proxy > 1.0, "Buster failed to reproduce paradox"
    print("ZB01 self-buster verified: naive estimator fooled; ascertainment guard required.")


if __name__ == "__main__":
    main()
