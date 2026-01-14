from typing import List, Dict


def emissions_calc(activity_value: float, emission_factor_kg_per_unit: float, unit: str = "MWh") -> Dict:
    co2e_kg = activity_value * emission_factor_kg_per_unit
    co2e_tons = co2e_kg / 1000

    return {
        "inputs": {
            "activity_value": activity_value,
            "unit": unit,
            "emission_factor_kg_per_unit": emission_factor_kg_per_unit,
        },
        "co2e_kg": round(co2e_kg, 2),
        "co2e_tons": round(co2e_tons, 4),
    }


def avoided_emissions(mwh: float, baseline_kg_per_mwh: float, new_kg_per_mwh: float) -> Dict:
    baseline_kg = mwh * baseline_kg_per_mwh
    new_kg = mwh * new_kg_per_mwh
    avoided_kg = baseline_kg - new_kg

    baseline_tons = baseline_kg / 1000
    new_tons = new_kg / 1000
    avoided_tons = avoided_kg / 1000

    return {
        "inputs": {
            "mwh": mwh,
            "baseline_kg_per_mwh": baseline_kg_per_mwh,
            "new_kg_per_mwh": new_kg_per_mwh,
        },
        "baseline_kg": round(baseline_kg, 2),
        "new_kg": round(new_kg, 2),
        "avoided_kg": round(avoided_kg, 2),
        "baseline_tons": round(baseline_tons, 4),
        "new_tons": round(new_tons, 4),
        "avoided_tons": round(avoided_tons, 4),
        "reduction_percent": round(100 * avoided_kg / baseline_kg, 1) if baseline_kg > 0 else 0,
    }


def report_rollup(items: List[Dict]) -> Dict:
    total_tons = sum(item.get("co2e_tons", 0) for item in items)
    by_label = {item.get("label", "unknown"): item.get("co2e_tons", 0) for item in items}

    top_contributors = sorted(
        [
            {
                "label": k,
                "co2e_tons": v,
                "percent_of_total": 100 * v / total_tons if total_tons > 0 else 0,
            }
            for k, v in by_label.items()
        ],
        key=lambda x: x["co2e_tons"],
        reverse=True,
    )[:5]

    return {
        "inputs": {
            "n_items": len(items),
        },
        "total_co2e_tons": round(total_tons, 4),
        "by_label": {k: round(v, 4) for k, v in by_label.items()},
        "top_contributors": top_contributors,
        "num_contributors": len(items),
    }
