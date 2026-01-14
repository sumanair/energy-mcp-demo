from typing import List, Dict
import statistics


def spark_spread(
    power_usd_per_mwh: float,
    gas_usd_per_mmbtu: float,
    heat_rate_mmbtu_per_mwh: float,
    co2_usd_per_ton: float = 0,
    emissions_ton_per_mwh: float = 0,
) -> Dict:
    fuel_cost_usd_per_mwh = gas_usd_per_mmbtu * heat_rate_mmbtu_per_mwh
    co2_cost_usd_per_mwh = co2_usd_per_ton * emissions_ton_per_mwh if co2_usd_per_ton > 0 else 0
    total_cost = fuel_cost_usd_per_mwh + co2_cost_usd_per_mwh
    spread_usd_per_mwh = power_usd_per_mwh - total_cost

    return {
        "inputs": {
            "power_usd_per_mwh": power_usd_per_mwh,
            "gas_usd_per_mmbtu": gas_usd_per_mmbtu,
            "heat_rate_mmbtu_per_mwh": heat_rate_mmbtu_per_mwh,
            "co2_usd_per_ton": co2_usd_per_ton,
            "emissions_ton_per_mwh": emissions_ton_per_mwh,
        },
        "fuel_cost_usd_per_mwh": round(fuel_cost_usd_per_mwh, 2),
        "co2_cost_usd_per_mwh": round(co2_cost_usd_per_mwh, 2),
        "spread_usd_per_mwh": round(spread_usd_per_mwh, 2),
        "in_the_money": spread_usd_per_mwh > 0,
    }


def battery_dispatch_greedy(
    prices_usd_per_mwh: List[float],
    power_mw: float,
    energy_mwh: float,
    roundtrip_efficiency: float = 0.90,
    initial_soc_mwh: float = 0,
) -> Dict:
    n = len(prices_usd_per_mwh)
    k = min(n // 4, 6)

    sorted_indices = sorted(range(n), key=lambda i: prices_usd_per_mwh[i])
    cheap_hours = set(sorted_indices[:k])
    expensive_hours = set(sorted_indices[-k:])

    actions_mw = [0.0] * n
    soc_mwh = [initial_soc_mwh]
    revenue = 0.0

    for i in range(n):
        current_soc = soc_mwh[-1]
        action = 0.0

        if i in cheap_hours and current_soc < energy_mwh * 0.95:
            charge_available = min(power_mw, (energy_mwh - current_soc))
            action = charge_available
        elif i in expensive_hours and current_soc > energy_mwh * 0.05:
            discharge_available = min(power_mw, current_soc)
            action = -discharge_available

        if action > 0:
            new_soc = current_soc + action * roundtrip_efficiency
        elif action < 0:
            new_soc = current_soc + action / roundtrip_efficiency
        else:
            new_soc = current_soc

        new_soc = max(0, min(energy_mwh, new_soc))
        revenue += -action * prices_usd_per_mwh[i]

        actions_mw.append(action)
        soc_mwh.append(new_soc)

    return {
        "inputs": {
            "hours": n,
            "power_mw": power_mw,
            "energy_mwh": energy_mwh,
            "roundtrip_efficiency": roundtrip_efficiency,
            "initial_soc_mwh": initial_soc_mwh,
        },
        "actions_mw": [round(a, 2) for a in actions_mw[:-1]],
        "soc_mwh": [round(s, 2) for s in soc_mwh],
        "estimated_revenue_usd": round(revenue, 2),
        "final_soc_mwh": round(soc_mwh[-1], 2),
    }


def var_lite(returns: List[float], alpha: float = 0.95) -> Dict:
    sorted_returns = sorted(returns)
    n = len(sorted_returns)
    percentile_index = max(0, int((1 - alpha) * n) - 1)

    var = sorted_returns[percentile_index]
    tail_returns = sorted_returns[: percentile_index + 1]
    es = statistics.mean(tail_returns) if tail_returns else var

    return {
        "inputs": {
            "n_observations": n,
            "alpha": alpha,
        },
        "var": round(var, 4),
        "es_expected_shortfall": round(es, 4),
        "percentile_index": percentile_index,
        "interpretation": f"At {int(alpha*100)}% confidence, losses could exceed {round(var, 4)} on {100-int(alpha*100)}% of scenarios",
    }
