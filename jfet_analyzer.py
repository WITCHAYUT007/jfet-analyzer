"""JFET Analyzer: N-channel JFET Transfer Characteristic and Self-Bias Q-point.

Model (Shockley), ideal DC in the saturation (pinch-off) region:
    I_D = I_DSS * (1 - V_GS / V_P) ** 2

Units used consistently throughout: currents in mA, resistances in kOhm,
voltages in V (so mA x kOhm = V). Valid range: V_P < 0, V_P <= V_GS <= 0.
At V_GS <= V_P the device is in cutoff (I_D = 0); V_GS > 0 is out of scope.

Self-bias: the gate loop gives V_GS = -I_D * R_S. Substituting into Shockley
and rearranging gives a quadratic in I_D:

    a*I_D^2 + b*I_D + c = 0
    a = I_DSS * (R_S / V_P)^2
    b = 2 * I_DSS * R_S / V_P - 1
    c = I_DSS

It has two roots; only the root with V_P <= V_GS <= 0 is physical.
Saturation requires V_DS >= V_GS - V_P, checked after solving.
"""

import argparse
import math
import sys


def validate_transfer_inputs(idss_ma: float, vp_v: float) -> None:
    """Validate Transfer inputs. Raise ValueError naming the bad field."""
    if not math.isfinite(idss_ma) or idss_ma <= 0:
        raise ValueError(f"I_DSS must be > 0 mA (got {idss_ma})")
    if not math.isfinite(vp_v) or vp_v >= 0:
        raise ValueError(f"V_P must be < 0 V for N-channel JFET (got {vp_v})")


def validate_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float) -> None:
    """Validate Self-Bias circuit inputs. Raise ValueError naming the bad field."""
    if not math.isfinite(vdd_v) or vdd_v <= 0:
        raise ValueError(f"V_DD must be > 0 V (got {vdd_v})")
    if not math.isfinite(rd_kohm) or rd_kohm < 0:
        raise ValueError(f"R_D must be >= 0 kOhm (got {rd_kohm})")
    if not math.isfinite(rs_kohm) or rs_kohm <= 0:
        raise ValueError(f"R_S must be > 0 kOhm (got {rs_kohm})")


def transfer_id(vgs_v: float, idss_ma: float, vp_v: float) -> float:
    """Drain current I_D (mA) at gate-source voltage V_GS (V) via Shockley."""
    validate_transfer_inputs(idss_ma, vp_v)
    if vgs_v > 0:
        raise ValueError(f"V_GS > 0 V is out of scope for this lab (got {vgs_v})")
    if vgs_v <= vp_v:
        return 0.0  # cutoff
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def sweep_transfer(idss_ma: float, vp_v: float, step_v: float = 0.1):
    """Return (vgs_list, id_list): sweep V_GS from V_P to 0 inclusive."""
    validate_transfer_inputs(idss_ma, vp_v)
    if not math.isfinite(step_v) or step_v <= 0:
        raise ValueError(f"step must be > 0 V (got {step_v})")
    n = int(round((0.0 - vp_v) / step_v))
    vgs_list = [round(vp_v + i * step_v, 10) for i in range(n + 1)]
    vgs_list[-1] = 0.0
    id_list = [transfer_id(vgs, idss_ma, vp_v) for vgs in vgs_list]
    return vgs_list, id_list


def check_saturation(vgsq_v: float, vdsq_v: float, vp_v: float) -> bool:
    """True if Q-point is in saturation: V_DS >= V_GS - V_P."""
    return vdsq_v >= vgsq_v - vp_v


def solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v):
    """Solve the Self-Bias Q-point. Return a dict, or None if no physical root.

    Currents in mA, resistances in kOhm, voltages in V.
    Keys: idq_ma, vgsq_v, vs_v, vd_v, vdsq_v, status ("OK" / "WARNING").
    """
    validate_transfer_inputs(idss_ma, vp_v)
    validate_bias_inputs(vdd_v, rd_kohm, rs_kohm)

    a = idss_ma * (rs_kohm / vp_v) ** 2
    b = 2.0 * idss_ma * rs_kohm / vp_v - 1.0
    c = idss_ma
    discriminant = b * b - 4.0 * a * c
    if discriminant < 0:
        return None

    sqrt_disc = math.sqrt(discriminant)
    candidates = []
    for idq_ma in ((-b - sqrt_disc) / (2.0 * a), (-b + sqrt_disc) / (2.0 * a)):
        vgsq_v = -idq_ma * rs_kohm
        # Physical root only: current >= 0 and V_P <= V_GS <= 0.
        if idq_ma >= -1e-12 and vp_v - 1e-9 <= vgsq_v <= 1e-9:
            candidates.append((max(idq_ma, 0.0), min(max(vgsq_v, vp_v), 0.0)))
    if not candidates:
        return None

    idq_ma, vgsq_v = candidates[0]
    vs_v = idq_ma * rs_kohm
    vd_v = vdd_v - idq_ma * rd_kohm
    vdsq_v = vd_v - vs_v
    status = "OK" if check_saturation(vgsq_v, vdsq_v, vp_v) else "WARNING"
    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vs_v": vs_v,
        "vd_v": vd_v,
        "vdsq_v": vdsq_v,
        "status": status,
    }


def print_table(vgs_list, id_list) -> None:
    print(f"{'V_GS (V)':>10}  {'I_D (mA)':>10}")
    print("-" * 23)
    for vgs, drain_current in zip(vgs_list, id_list):
        print(f"{vgs:10.2f}  {drain_current:10.4f}")


def print_qpoint(qpoint) -> None:
    if qpoint is None:
        print("Q-point: WARNING - no valid root in the physical range (V_P <= V_GS <= 0)")
        return
    print("Self-Bias Q-point:")
    print(f"  I_DQ  = {qpoint['idq_ma']:.4f} mA")
    print(f"  V_GSQ = {qpoint['vgsq_v']:.4f} V")
    print(f"  V_S   = {qpoint['vs_v']:.4f} V")
    print(f"  V_D   = {qpoint['vd_v']:.4f} V")
    print(f"  V_DSQ = {qpoint['vdsq_v']:.4f} V")
    print(f"  Status: {qpoint['status']}")
    if qpoint["status"] == "WARNING":
        print("  WARNING: V_DSQ < V_GSQ - V_P (not in saturation; Shockley model does not apply)")


def save_plot(vgs_list, id_list, path: str, qpoint=None) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.figure(figsize=(8, 5))
    plt.plot(vgs_list, id_list, marker="o", markersize=3, label="Shockley transfer")
    if qpoint is not None:
        plt.plot(
            qpoint["vgsq_v"],
            qpoint["idq_ma"],
            marker="*",
            markersize=16,
            color="red",
            label="Q-point",
        )
    plt.axhline(0, color="gray", linewidth=0.8)
    plt.xlabel("V_GS (V)")
    plt.ylabel("I_D (mA)")
    plt.title("N-channel JFET Transfer Characteristic")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="N-channel JFET transfer curve (Shockley) + self-bias Q-point"
    )
    parser.add_argument("--idss", type=float, default=8.0, help="I_DSS in mA (> 0), default 8")
    parser.add_argument("--vp", type=float, default=-4.0, help="V_P = V_GS(off) in V (< 0), default -4")
    parser.add_argument("--vdd", type=float, default=12.0, help="V_DD in V (> 0), default 12")
    parser.add_argument("--rd", type=float, default=2.0, help="R_D in kOhm (>= 0), default 2")
    parser.add_argument("--rs", type=float, default=1.0, help="R_S in kOhm (> 0), default 1")
    parser.add_argument("--step", type=float, default=0.1, help="V_GS sweep step in V, default 0.1")
    parser.add_argument("--plot-out", default="transfer.png", help="Save plot to this PNG path")
    args = parser.parse_args(argv)

    try:
        validate_transfer_inputs(args.idss, args.vp)
        validate_bias_inputs(args.vdd, args.rd, args.rs)
        vgs_list, id_list = sweep_transfer(args.idss, args.vp, args.step)
        qpoint = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    print(
        f"I_DSS = {args.idss:g} mA, V_P = {args.vp:g} V, step = {args.step:g} V; "
        f"V_DD = {args.vdd:g} V, R_D = {args.rd:g} kOhm, R_S = {args.rs:g} kOhm"
    )
    print_table(vgs_list, id_list)
    print()
    print_qpoint(qpoint)
    if args.plot_out:
        save_plot(vgs_list, id_list, args.plot_out, qpoint)
        print(f"Saved plot to {args.plot_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
