from typing import List, Dict


def degree_days(temps_f: List[float], base_temp_f: float = 65, mode: str = "BOTH") -> Dict:
    hdd_daily = [max(0, base_temp_f - t) for t in temps_f]
    cdd_daily = [max(0, t - base_temp_f) for t in temps_f]

    result = {
        "base_temp_f": base_temp_f,
        "days": len(temps_f),
        "hdd_daily": hdd_daily if mode in ["HDD", "BOTH"] else None,
        "cdd_daily": cdd_daily if mode in ["CDD", "BOTH"] else None,
    }

    if mode in ["HDD", "BOTH"]:
        result["hdd"] = sum(hdd_daily)
    if mode in ["CDD", "BOTH"]:
        result["cdd"] = sum(cdd_daily)

    return result


def n_minus_one_check(
    peak_load_mw: float,
    total_capacity_mw: float,
    largest_unit_mw: float,
    reserve_requirement_mw: float = 0,
) -> Dict:
    capacity_after_contingency_mw = total_capacity_mw - largest_unit_mw
    required_capacity_mw = peak_load_mw + reserve_requirement_mw
    margin_mw = capacity_after_contingency_mw - required_capacity_mw
    passes = margin_mw >= 0

    flags = []
    if margin_mw < 0:
        flags.append(f"Contingency margin shortfall: {abs(margin_mw):.1f} MW")
    if margin_mw < 500:
        flags.append("Warning: tight margin after contingency")

    return {
        "inputs": {
            "peak_load_mw": peak_load_mw,
            "total_capacity_mw": total_capacity_mw,
            "largest_unit_mw": largest_unit_mw,
            "reserve_requirement_mw": reserve_requirement_mw,
        },
        "capacity_after_contingency_mw": capacity_after_contingency_mw,
        "required_capacity_mw": required_capacity_mw,
        "margin_mw": margin_mw,
        "passes": passes,
        "flags": flags,
    }


def dispatch_sanity(
    load_mw: float,
    online_gen_mw: float,
    available_reserves_mw: float,
    required_reserves_mw: float,
    net_ramp_need_mw_per_min: float,
    net_ramp_available_mw_per_min: float,
) -> Dict:
    energy_balance_mw = online_gen_mw - load_mw
    reserve_margin_mw = available_reserves_mw - required_reserves_mw
    ramp_margin_mw_per_min = net_ramp_available_mw_per_min - net_ramp_need_mw_per_min

    ok = energy_balance_mw >= 0 and reserve_margin_mw >= 0 and ramp_margin_mw_per_min >= 0
    flags = []

    if energy_balance_mw < 0:
        flags.append(f"Generation deficit: {abs(energy_balance_mw):.1f} MW short")
    if reserve_margin_mw < 0:
        flags.append(f"Reserve shortfall: {abs(reserve_margin_mw):.1f} MW")
    if ramp_margin_mw_per_min < 0:
        flags.append(
            f"Ramp inadequate: need {net_ramp_need_mw_per_min:.1f} MW/min, have {net_ramp_available_mw_per_min:.1f}"
        )

    return {
        "inputs": {
            "load_mw": load_mw,
            "online_gen_mw": online_gen_mw,
            "available_reserves_mw": available_reserves_mw,
            "required_reserves_mw": required_reserves_mw,
            "net_ramp_need_mw_per_min": net_ramp_need_mw_per_min,
            "net_ramp_available_mw_per_min": net_ramp_available_mw_per_min,
        },
        "energy_balance_mw": energy_balance_mw,
        "reserve_margin_mw": reserve_margin_mw,
        "ramp_margin_mw_per_min": ramp_margin_mw_per_min,
        "ok": ok,
        "flags": flags,
    }
