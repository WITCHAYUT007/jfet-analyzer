"""Lab 06 core solver: FET bias & Q-point for JFET / d-MOSFET / e-MOSFET.

Units throughout: currents in mA, resistances in kOhm, voltages in V,
e-MOSFET transconductance parameter K in mA/V^2 (so mA x kOhm = V).

Device models (ideal DC, saturation square-law):
  * JFET / d-MOSFET (Shockley): ID = IDSS * (1 - VGS/VP)^2, IDSS > 0, VP < 0
      - JFET valid only for VP <= VGS <= 0 (VGS > 0: INVALID)
      - d-MOSFET: VGS > 0 allowed by the model (enhancement portion)
      - VGS <= VP -> cutoff, ID = 0
  * e-MOSFET: ID = K * (VGS - VT)^2 for VGS > VT, else cutoff (ID = 0)

Every bias circuit reduces to one linear relation  VGS = VG0 - ID*Reff:
  fixed:    VG0 = VG,                    Reff = 0     (VS = 0)
  self:     VG0 = 0,                     Reff = RS
  divider:  VG0 = VDD*R2/(R1+R2),        Reff = RS
  feedback: VG0 = VDD,                   Reff = RD    (EE09, gate tied to drain)

Substituting the bias line into the device law gives a quadratic in ID.
All roots are solved analytically and filtered to the physical root(s):
ID >= 0 and VGS inside the device's operating domain. Saturation is then
checked: Shockley devices need VDS >= VGS - VP; e-MOSFET (on) needs
VDS >= VGS - VT.
"""

import math

DEVICES = ("jfet", "dmos", "emos")
BIASES = ("fixed", "self", "divider", "feedback")

# Valid device/bias combinations -> EE codes (Lab 06 section 02)
CASE_OF = {
    ("jfet", "fixed"): "EE01",
    ("jfet", "self"): "EE02",
    ("jfet", "divider"): "EE03",
    ("dmos", "fixed"): "EE04",
    ("dmos", "self"): "EE05",
    ("dmos", "divider"): "EE06",
    ("emos", "fixed"): "EE07",
    ("emos", "divider"): "EE08",
    ("emos", "feedback"): "EE09",
}

# Reference presets (Lab 06 section 08; EE01/EE05 values chosen by the student)
PRESETS = {
    "EE01": ("jfet", "fixed", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=-2)),
    "EE02": ("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4)),
    "EE03": ("jfet", "divider", dict(vdd=15, rd=1, rs=1, idss=8, vp=-4, r1=400, r2=100)),
    "EE04": ("dmos", "fixed", dict(vdd=15, rd=0.5, rs=0, idss=8, vp=-4, vg=1)),
    "EE05": ("dmos", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=-4)),
    "EE06": ("dmos", "divider", dict(vdd=15, rd=0.5, rs=0.2, idss=8, vp=-4, r1=400, r2=100)),
    "EE07": ("emos", "fixed", dict(vdd=15, rd=2, rs=0, vt=2, k=1, vg=4)),
    "EE08": ("emos", "divider", dict(vdd=15, rd=2, rs=0.5, vt=2, k=0.5, r1=200, r2=100)),
    "EE09": ("emos", "feedback", dict(vdd=12, rd=2, rs=0, vt=2, k=1)),
}

EPS = 1e-9


def _num(params, key, required=True, default=None):
    value = params.get(key, default)
    if value is None:
        if required:
            raise ValueError(f"missing required input: {key}")
        return None
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number (got {value})")
    return value


def device_current_ma(device, vgs, params):
    """Device law only (no bias circuit). Domain restrictions applied by caller."""
    if device in ("jfet", "dmos"):
        if vgs <= params["vp"]:
            return 0.0
        return params["idss"] * (1.0 - vgs / params["vp"]) ** 2
    # emos
    if vgs <= params["vt"]:
        return 0.0
    return params["k"] * (vgs - params["vt"]) ** 2


def _validate_and_bias_line(device, bias, params):
    """Validate inputs; return (clean_params, vg0, reff, vg_node_hint)."""
    if device not in DEVICES:
        raise ValueError(f"unknown device type: {device!r} (use one of {DEVICES})")
    if bias not in BIASES:
        raise ValueError(f"unknown bias type: {bias!r} (use one of {BIASES})")
    if (device, bias) not in CASE_OF:
        raise ValueError(
            f"unsupported combination {device}+{bias}: "
            f"valid pairs are {sorted(set(f'{d}/{b}' for d, b in CASE_OF))}"
        )

    p = {}
    p["vdd"] = _num(params, "vdd")
    p["rd"] = _num(params, "rd")
    if p["vdd"] <= 0:
        raise ValueError(f"VDD must be > 0 V (got {p['vdd']})")
    if p["rd"] < 0:
        raise ValueError(f"RD must be >= 0 kOhm (got {p['rd']})")

    if device in ("jfet", "dmos"):
        p["idss"] = _num(params, "idss")
        p["vp"] = _num(params, "vp")
        if p["idss"] <= 0:
            raise ValueError(f"IDSS must be > 0 mA (got {p['idss']})")
        if p["vp"] >= 0:
            raise ValueError(f"VP must be < 0 V for N-channel (got {p['vp']})")
    else:
        p["vt"] = _num(params, "vt")
        p["k"] = _num(params, "k")
        if p["k"] <= 0:
            raise ValueError(f"K must be > 0 mA/V^2 (got {p['k']})")

    rs_given = params.get("rs")
    if bias == "fixed":
        p["rs"] = 0.0
        if rs_given not in (None, 0, 0.0):
            raise ValueError("Fixed bias: RS must be 0 (source grounded)")
        p["vg"] = _num(params, "vg")
        return p, p["vg"], 0.0
    if bias == "self":
        p["rs"] = _num(params, "rs")
        if p["rs"] <= 0:
            raise ValueError(f"Self-bias requires RS > 0 kOhm (got {p['rs']})")
        return p, 0.0, p["rs"]
    if bias == "divider":
        p["r1"] = _num(params, "r1")
        p["r2"] = _num(params, "r2")
        if p["r1"] <= 0 or p["r2"] <= 0:
            raise ValueError(f"R1 and R2 must be > 0 kOhm (got R1={p['r1']}, R2={p['r2']})")
        p["rs"] = _num(params, "rs", required=False, default=0.0)
        if p["rs"] < 0:
            raise ValueError(f"RS must be >= 0 kOhm (got {p['rs']})")
        vg0 = p["vdd"] * p["r2"] / (p["r1"] + p["r2"])
        return p, vg0, p["rs"]
    # feedback (EE09 only, e-MOSFET)
    p["rs"] = 0.0
    if rs_given not in (None, 0, 0.0):
        raise ValueError("Feedback bias (EE09): RS must be 0 (source grounded)")
    if p["rd"] <= 0:
        raise ValueError("Feedback bias (EE09) requires RD > 0 kOhm (it sets VGS)")
    return p, p["vdd"], p["rd"]


def _on_roots(device, vg0, reff, p):
    """All ID roots of device+bias where the device is in its 'on' domain."""
    if reff == 0.0:
        vgs = vg0
        if device == "jfet" and vgs > 0:
            return []
        if device == "emos" and vgs <= p["vt"]:
            return []
        if device in ("jfet", "dmos") and vgs <= p["vp"]:
            return []
        return [(device_current_ma(device, vgs, p), vgs)]

    if device in ("jfet", "dmos"):
        # ID = IDSS*((VP-VG0) + Reff*ID)^2 / VP^2  ->  a ID^2 + b ID + c = 0
        vp = p["vp"]
        a = p["idss"] * reff**2 / vp**2
        b = 2.0 * p["idss"] * (vp - vg0) * reff / vp**2 - 1.0
        c = p["idss"] * (vp - vg0) ** 2 / vp**2
    else:
        # ID = K*((VG0-VT) - Reff*ID)^2
        a = p["k"] * reff**2
        b = -2.0 * p["k"] * (vg0 - p["vt"]) * reff - 1.0
        c = p["k"] * (vg0 - p["vt"]) ** 2

    disc = b * b - 4.0 * a * c
    if disc < 0:
        return []
    sq = math.sqrt(disc)
    roots = []
    for idq in ((-b - sq) / (2.0 * a), (-b + sq) / (2.0 * a)):
        vgs = vg0 - idq * reff
        if idq < -1e-9:
            continue
        idq = max(idq, 0.0)
        if device == "jfet" and not (p["vp"] - EPS <= vgs <= EPS):
            continue
        if device == "dmos" and vgs < p["vp"] - EPS:
            continue
        if device == "emos" and vgs <= p["vt"]:
            continue
        roots.append((idq, vgs))
    return roots


def _transfer_range(device, vg0, reff, p, vgsq):
    if device == "jfet":
        return p["vp"], 0.0
    if device == "dmos":
        return p["vp"], max(0.0, vg0, vgsq if vgsq is not None else 0.0)
    # emos
    xmin = min(0.0, vg0)
    if vgsq is not None:
        xmax = max(vgsq, p["vt"])
        if reff == 0.0:
            xmax = max(xmax, vg0)
        elif vg0 > xmax:  # divider endpoint visible unless feedback (VG0=VDD)
            xmax = vg0 if reff != p["rd"] or p["rs"] > 0 else xmax + 0.5 * max(vgsq - p["vt"], 1.0)
    else:
        xmax = max(p["vt"], min(vg0, p["vt"] + 2.0))
    return xmin, xmax


def _series(device, p, xmin, xmax, n=201):
    pts = []
    for i in range(n):
        x = xmin + (xmax - xmin) * i / (n - 1)
        pts.append([round(x, 6), round(device_current_ma(device, x, p), 6)])
    return pts


def _bias_line(vg0, reff, xmin, xmax, ymax):
    if reff == 0.0:
        return {"type": "vertical", "points": [[round(vg0, 6), 0.0], [round(vg0, 6), round(ymax, 6)]]}
    pts = []
    for x in (xmin, xmax):
        y = (vg0 - x) / reff
        if y >= -EPS:
            pts.append([round(x, 6), round(max(y, 0.0), 6)])
    if xmin < vg0 < xmax:
        pts.append([round(vg0, 6), 0.0])
    pts = sorted(set(map(tuple, pts)))
    # keep only the segment with ID >= 0 (endpoints of the clipped segment)
    return {"type": "line", "points": [list(pt) for pt in pts[:2]] if len(pts) > 2 else [list(pt) for pt in pts]}


def _load_line(vdd, rd, rs):
    total = rd + rs
    if total <= 0:
        return {"type": "vertical", "points": [[vdd, 0.0], [vdd, 0.0]]}
    return {"type": "line", "points": [[round(vdd, 6), 0.0], [0.0, round(vdd / total, 6)]]}


def solve_fet(device, bias, params):
    """Solve one FET bias case. Returns a JSON-serializable dict (see design doc)."""
    p, vg0, reff = _validate_and_bias_line(device, bias, params)
    case_code = CASE_OF[(device, bias)]

    roots = _on_roots(device, vg0, reff, p)
    status = None
    message = ""
    idq = vgsq = None
    if roots:
        # Deterministic physical-root choice: smallest ID if more than one survives.
        idq, vgsq = min(roots, key=lambda r: r[0])
    else:
        # No 'on' root: cutoff only if ID=0 is consistent with the bias line.
        if device == "jfet" and vg0 > 0:
            status = "INVALID"
            message = "No physical root: JFET VGS would be > 0 V (outside Shockley domain)."
        elif device in ("jfet", "dmos") and vg0 <= p["vp"]:
            status, idq, vgsq = "CUTOFF", 0.0, vg0
            message = "Cutoff: VGS <= VP, so ID = 0 by the Shockley model."
        elif device == "emos" and vg0 <= p["vt"]:
            status, idq, vgsq = "CUTOFF", 0.0, vg0
            message = "Cutoff: VGS <= VT, enhancement MOSFET is off (ID = 0)."
        else:
            status = "INVALID"
            message = "No physical root in the device operating domain."

    vs = vd = vds = vg_node = sat_limit = None
    if idq is not None:
        vs = idq * p["rs"]
        vd = p["vdd"] - idq * p["rd"]
        vds = vd - vs
        vg_node = vd if bias == "feedback" else vg0
        if status is None:
            if device in ("jfet", "dmos"):
                sat_limit = vgsq - p["vp"]
            else:
                sat_limit = vgsq - p["vt"]
            if vds >= sat_limit - EPS:
                status = "OK"
                message = "Saturation model valid (VDS >= VGS - Vth/P)."
            else:
                status = "WARNING"
                message = "Not in saturation (VDS < VGS - Vth/P): Shockley/square-law ID is not valid here."

    xmin, xmax = _transfer_range(device, vg0, reff, p, vgsq)
    points = _series(device, p, xmin, xmax)
    ymax = max((pt[1] for pt in points), default=0.0)
    if idq:
        ymax = max(ymax, idq)
    result = {
        "case": case_code,
        "device": device,
        "bias": bias,
        "status": status,
        "message": message,
        "idq_ma": round(idq, 6) if idq is not None else None,
        "vgsq_v": round(vgsq, 6) if vgsq is not None else None,
        "vdsq_v": round(vds, 6) if vds is not None else None,
        "vg_v": round(vg_node, 6) if vg_node is not None else round(vg0, 6),
        "vs_v": round(vs, 6) if vs is not None else None,
        "vd_v": round(vd, 6) if vd is not None else None,
        "saturation_limit_v": round(sat_limit, 6) if sat_limit is not None else None,
        "vg0_v": round(vg0, 6),
        "reff_kohm": round(reff, 6),
        "transfer": {
            "x_min": round(xmin, 6),
            "x_max": round(xmax, 6),
            "points": points,
            "bias_line": _bias_line(vg0, reff, xmin, xmax, ymax),
        },
        "load_line": _load_line(p["vdd"], p["rd"], p["rs"]),
        "params": p,
    }
    return result


def solve_preset(code):
    device, bias, params = PRESETS[code.upper()]
    return solve_fet(device, bias, dict(params))


if __name__ == "__main__":
    for code in sorted(PRESETS):
        r = solve_preset(code)
        print(
            f"{code} {r['device']:5s}/{r['bias']:9s} status={r['status']:7s} "
            f"IDQ={r['idq_ma']} mA VGSQ={r['vgsq_v']} V VDSQ={r['vdsq_v']} V"
        )
