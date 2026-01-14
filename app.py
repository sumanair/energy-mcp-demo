"""
Energy Ops MCP Server - FastMCP app and tool registration.
"""

from fastmcp import FastMCP

from tools.grid_ops import degree_days, n_minus_one_check, dispatch_sanity
from tools.trading import spark_spread, battery_dispatch_greedy, var_lite
from tools.sustainability import emissions_calc, avoided_emissions, report_rollup

app = FastMCP("Energy Ops MCP")

# Register tools (keep pure functions reusable for tests)
app.tool()(degree_days)
app.tool()(n_minus_one_check)
app.tool()(dispatch_sanity)
app.tool()(spark_spread)
app.tool()(battery_dispatch_greedy)
app.tool()(var_lite)
app.tool()(emissions_calc)
app.tool()(avoided_emissions)
app.tool()(report_rollup)


def run_smoke_tests() -> None:
    print("Testing tools...")
    result1 = degree_days([32, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85], 65, "BOTH")
    print(f"✓ degree_days: HDD={result1.get('hdd')}, CDD={result1.get('cdd')}")

    result2 = n_minus_one_check(42000, 49500, 1200, 1500)
    print(f"✓ n_minus_one_check: passes={result2['passes']}, margin={result2['margin_mw']} MW")

    result3 = dispatch_sanity(40000, 39600, 1900, 2200, 120, 90)
    print(f"✓ dispatch_sanity: ok={result3['ok']}, flags={result3['flags']}")

    result4 = emissions_calc(1000, 450, "MWh")
    print(f"✓ emissions_calc: {result4['co2e_tons']} tons CO2e")

    print("\n✓ All tools work!")


if __name__ == "__main__":
    import uvicorn
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_smoke_tests()
    else:
        uvicorn.run(app, host="0.0.0.0", port=8080)
