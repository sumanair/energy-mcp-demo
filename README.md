# Energy Ops MCP Server

A remote MCP server exposing 9 energy industry tools for ChatGPT Enterprise via MCP Connectors.

**What this does:** Gives ChatGPT real computational tools for energy analysis—grid reliability, trading profitability, and emissions reporting. No external APIs, no credentials, fully self-contained.

**Use case:** In ChatGPT, ask questions like:
- "Compute HDD/CDD for these temps" → Get actual degree days
- "Does the grid pass N-1 contingency?" → Get reliability analysis
- "What's the spark spread on gas generation?" → Get trading profitability
- "How much CO2 avoided?" → Get emissions calculations

## 9 Tools Across 3 Bundles

### Grid/Ops Bundle (System Reliability & Dispatch)

- **degree_days**: Calculate Heating Degree Days (HDD) and Cooling Degree Days (CDD) from temperature series.
  - Inputs: temps (°F), base_temp (default 65°F), mode (HDD/CDD/BOTH)
  - Returns: daily arrays and totals
  - Use: HVAC load forecasting, energy demand estimation

- **n_minus_one_check**: N-1 contingency analysis—does the system survive the loss of its largest generating unit?
  - Inputs: peak load, total capacity, largest unit size, reserve requirement
  - Returns: capacity after contingency, margin, pass/fail, flags
  - Use: Reliability validation for grid operators

- **dispatch_sanity**: Real-time dispatch balance check: energy supply vs. demand, reserve adequacy, ramp capability.
  - Inputs: load, online generation, available/required reserves, ramp need vs. available
  - Returns: balance margins, pass/fail, diagnostic flags
  - Use: Operational sanity checks during peak demand or contingencies

### Trading/Risk Bundle (Asset Profitability & Risk Metrics)

- **spark_spread**: Profitability proxy for gas-fired generation.
  - Inputs: power price ($/MWh), gas price ($/MMBtu), heat rate (MMBtu/MWh), optional CO2 cost ($/ton) and emissions intensity (ton/MWh)
  - Returns: fuel cost, CO2 cost, spread, in-the-money flag
  - Use: Trading decisions, bid/offer strategy, margin analysis

- **battery_dispatch_greedy**: Toy storage dispatch scheduler (greedy heuristic: charge on cheap hours, discharge on expensive).
  - Inputs: hourly price series, power rating (MW), energy capacity (MWh), round-trip efficiency, initial SOC
  - Returns: dispatch schedule (MW per hour), SOC trajectory, estimated revenue
  - Use: Storage arbitrage demonstration, toy optimization

- **var_lite**: Historical Value at Risk (VaR) and Expected Shortfall (ES) on return series.
  - Inputs: returns (e.g., daily P&L), alpha (confidence level, default 0.95)
  - Returns: VaR threshold, ES (avg tail loss), interpretation
  - Use: Portfolio risk quantification, stress testing

### Sustainability Bundle (Emissions & Reporting)

- **emissions_calc**: Activity-based emissions.
  - Inputs: activity value (e.g., MWh), emission factor (kg CO2e/unit), unit label
  - Returns: CO2e in kg and metric tons
  - Use: Scope 2 (indirect) emissions, fuel combustion emissions

- **avoided_emissions**: Baseline vs. improved scenario comparison.
  - Inputs: energy (MWh), baseline emission factor (kg CO2e/MWh), new emission factor (kg CO2e/MWh)
  - Returns: avoided kg/tons, baseline/new totals, reduction %
  - Use: Clean energy credits, renewable displacement quantification, mitigation impact assessment

- **report_rollup**: Aggregate emissions line items into summary report.
  - Inputs: list of {label, co2e_tons} objects
  - Returns: total, by-label breakdown, top 5 contributors with % of total
  - Use: Consolidated emissions reporting, dashboard summaries

## Quick Start

### Project Structure

```
energy-mcp-demo/
  app.py                    # FastMCP app & tool registration
  server.py                 # uvicorn entrypoint
  requirements.txt          # Python dependencies
  Dockerfile                # Container build
  tools/
    grid_ops.py             # degree_days, n_minus_one_check, dispatch_sanity
    trading.py              # spark_spread, battery_dispatch_greedy, var_lite
    sustainability.py       # emissions_calc, avoided_emissions, report_rollup
```

### Local Setup & Testing

#### 1. Install Dependencies

```bash
cd /path/to/energy-mcp-demo
pip install -r requirements.txt
```

#### 2. Run Smoke Tests (Test Pure Functions Directly)

```bash
python app.py test
```

Expected output:
```
Testing tools...
✓ degree_days: HDD=138, CDD=50
✓ n_minus_one_check: passes=True, margin=4800 MW
✓ dispatch_sanity: ok=False, flags=['Generation deficit: 400.0 MW short', ...]
✓ emissions_calc: 450.0 tons CO2e
✓ All tools work!
```

#### 3. Start Server Locally

```bash
python server.py
```

Expected output:
```
INFO:     Started server process [...]
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
```

#### 4. Test MCP Endpoint (in another terminal)

The server exposes an MCP-compatible HTTP endpoint. FastMCP auto-generates tool schemas and handles SSE streaming.

```bash
# Check server is alive
curl -s http://localhost:8080/ | head -20

# The MCP tools are available for clients (including ChatGPT) to discover and invoke
```

#### 5. Test with Docker (Optional)

```bash
docker build -t energy-mcp .
docker run -p 8080:8080 energy-mcp
```

Then test on http://localhost:8080 as above.

## Remote Deployment (Fly.io)

### Prerequisites

Install [flyctl](https://fly.io/docs/getting-started/installing-flyctl/):

```bash
# macOS
brew install flyctl

# Other OS: see https://fly.io/docs/getting-started/installing-flyctl/
```

### Deploy Steps

```bash
# From project directory
cd /path/to/energy-mcp-demo

# Step 1: Create Fly app (first time only)
fly launch

# This will prompt for app name (e.g., "energy-ops-mcp") and region.
# Fly will auto-detect Dockerfile and create fly.toml config.

# Step 2: Deploy
fly deploy

# Step 3: Check status
fly status

# Step 4: View logs
fly logs

# Step 5: Get your public URL
fly info
```

After deployment, your server will be available at:
```
https://<app-name>.fly.dev
```

E.g., `https://energy-ops-mcp.fly.dev`

### Verify Remote Deployment

The MCP server uses SSE (Server-Sent Events) transport, which is how ChatGPT Connectors communicate with MCP servers.

**Quick health check:**
```bash
curl -s https://energy-mcp-demo.fly.dev/sse -N 2>&1 | head -5
```

You should see SSE stream output starting with `:` (heartbeat).

**Full testing:** Use the testing section below with Python, or connect directly via ChatGPT UI.

### Redeploy After Changes

```bash
git add .
git commit -m "Update tools"
fly deploy
```

## Testing the MCP Server

### Architecture: How MCP Works

The **Model Context Protocol (MCP)** is a standardized interface for connecting LLMs (like ChatGPT) to external tools and data sources.

**Flow:**
1. **ChatGPT requests tool list** → MCP server responds with all 9 tool schemas (inputs, outputs, descriptions)
2. **User asks ChatGPT a question** → ChatGPT determines which tool(s) to call
3. **ChatGPT invokes tool** → Sends structured JSON payload to MCP server
4. **MCP server executes tool** → Runs pure Python function, returns JSON result
5. **ChatGPT receives result** → Incorporates result into response to user

**Key property:** ChatGPT can see tool schemas, so it knows exactly what each tool does and what parameters it needs. No hallucination—actual computations.

### Server Capabilities

This MCP server exposes **9 production-ready tools** across **3 domains:**

| Domain | Tools | Use Case |
|--------|-------|----------|
| **Grid/Ops** | degree_days, n_minus_one_check, dispatch_sanity | Power grid reliability & operational metrics |
| **Trading/Risk** | spark_spread, battery_dispatch_greedy, var_lite | Energy asset profitability & portfolio risk |
| **Sustainability** | emissions_calc, avoided_emissions, report_rollup | Carbon accounting & ESG reporting |

**All tools:**
- ✓ Pure compute (no external APIs, no I/O, no databases)
- ✓ Deterministic (same inputs → same outputs, always)
- ✓ Fast (<100ms per call)
- ✓ Return structured JSON (no ambiguity)

### Testing via ChatGPT UI (Recommended)

#### Step 1: Enable Developer Mode

1. Open ChatGPT → **Settings** (bottom left)
2. Navigate to **Connectors** tab
3. Scroll to **Advanced** section
4. Toggle **Developer mode** ON

#### Step 2: Add MCP Connector

1. Click **+ Add new connector**
2. Select **MCP** from the list
3. Enter your server URL:
   - **Local testing:** `http://localhost:8080`
   - **Remote (Fly.io):** `https://energy-mcp-demo.fly.dev`
4. Click **Save**
5. ChatGPT will fetch tool schemas and display success message

#### Step 3: Verify Connection

In ChatGPT, type:
```
List all the tools you have access to.
```

ChatGPT should respond with a list of 9 energy tools.

#### Step 4: Test in ChatGPT

Once connected, ChatGPT will automatically call the right tools. Try these prompts:

#### Grid/Ops Tests

**Degree Days:**
```
Compute HDD/CDD for temps [32, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85]. Use base 65F.
```

**N-1 Contingency:**
```
Peak load 42,000 MW, total capacity 49,500 MW, largest unit 1,200 MW, reserve req 1,500 MW — does this system pass N-1?
```

**Dispatch Sanity:**
```
Load 40,000 MW, online gen 39,600 MW, available reserves 1,900 MW, required reserves 2,200 MW, ramp need 120 MW/min, ramp available 90 MW/min — what's wrong?
```

#### Trading/Risk Tests

**Spark Spread:**
```
Power at $42/MWh, gas at $4/MMBtu, heat rate 7.5 MMBtu/MWh, CO2 $50/ton, emissions 0.4 ton/MWh — what's the spark spread and is it profitable?
```

**Battery Dispatch:**
```
Hourly prices: [25, 30, 45, 50, 55, 48, 40, 32] $/MWh. Battery: 100 MW, 500 MWh capacity, 90% round-trip efficiency, starting at 50% SOC. What's the optimal greedy dispatch and revenue?
```

**VaR Analysis:**
```
Daily returns: [-0.05, -0.03, -0.01, 0.00, 0.01, 0.02, 0.04, -0.02, 0.03, -0.04]. Compute 95% VaR and Expected Shortfall.
```

#### Sustainability Tests

**Emissions Calculator:**
```
1,000 MWh of coal generation at 850 kg CO2/MWh. What's the total CO2e in metric tons?
```

**Avoided Emissions:**
```
1,000 MWh: baseline coal at 850 kg CO2/MWh, new renewable at 50 kg CO2/MWh. How much CO2 is avoided?
```

**Emissions Report:**
```
Aggregate these emissions sources:
- Coal: 1,200 tons
- Gas: 450 tons
- Oil: 80 tons
- Fugitive methane: 120 tons
Give me a rollup with top contributors.
```

### Testing via HTTP (Advanced)

The MCP server uses **SSE (Server-Sent Events)** transport for MCP protocol communication. This is a stateful protocol that requires proper session handling. For simple tool testing, we recommend:

1. **Test in Python directly** (simplest - see below)
2. **Use ChatGPT UI** (what ChatGPT Connectors do - see above)  
3. **Build an MCP client** (advanced - requires proper SSE/JSON-RPC handling)

#### Test Tools Directly in Python

Import and call tools directly from your Python code:

```python
from tools.grid_ops import degree_days, n_minus_one_check, dispatch_sanity
from tools.trading import spark_spread, battery_dispatch_greedy, var_lite
from tools.sustainability import emissions_calc, avoided_emissions, report_rollup

# Example 1: Degree Days (Grid/Ops)
result = degree_days([32, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85], 65, "BOTH")
print(f"HDD: {result['hdd']}, CDD: {result['cdd']}")
# Output: HDD: 138, CDD: 50

# Example 2: Spark Spread (Trading/Risk)
spread = spark_spread(42, 4.0, 7.5, 50, 0.4)
print(f"Spread: ${spread['spread_usd_per_mwh']}/MWh, ITM: {spread['in_the_money']}")
# Output: Spread: $-8.0/MWh, ITM: False

# Example 3: Emissions (Sustainability)
emis = emissions_calc(1000, 450, "MWh")
print(f"CO2e: {emis['total_metric_tons_co2e']} tons")
# Output: CO2e: 450.0 tons

# Example 4: N-1 Contingency
n1 = n_minus_one_check(42000, 49500, 1200, 1500)
print(f"Passes N-1: {n1['passes']}, Margin: {n1['margin_mw']} MW")
# Output: Passes N-1: True, Margin: 4800 MW
```

#### Building an MCP Client (Advanced)

If you want to build a custom client that communicates with the server's SSE endpoint, you'll need to:

1. Establish connection to `/sse` endpoint (returns Server-Sent Events stream)
2. Send MCP JSON-RPC messages via POST to the same session
3. Receive MCP JSON-RPC responses via the SSE stream
4. Parse tool schemas and invoke tools

**Health check (SSE is working):**
```bash
# Local
curl -s -N http://localhost:8080/sse | head -3

# Remote  
curl -s -N https://energy-mcp-demo.fly.dev/sse | head -3
```

This shows the SSE stream is active (look for `:` heartbeats and `event:` messages).

## Architecture & Design

- **Framework:** FastMCP (Python MCP SDK)
- **Transport:** HTTP/SSE (Streamable via Uvicorn)
- **Hosting:** Fly.io (lightweight, auto-scaling container platform)
- **Dependencies:** Minimal—only fastmcp, uvicorn, pydantic
- **External APIs:** None—all pure compute
- **Authentication:** None required
- **Cost:** Fly.io free tier covers demo workload (~$5/month for persistent deployment)

## Performance & Reliability

- **Latency:** All tools complete in <100ms (pure math, no I/O)
- **Determinism:** Same inputs always produce same outputs
- **Scale:** Single container handles thousands of RPS (no database bottleneck)
- **Uptime:** Fly.io standard SLA (99.5% within region)

## Troubleshooting

### Local Server Won't Start
- Check port 8080 is available: `lsof -i :8080`
- Check Python version: `python --version` (requires 3.11+)
- Check dependencies: `pip list | grep fastmcp`

### Remote Deployment Issues
- Check Fly logs: `fly logs --recent`
- Rebuild & redeploy: `fly deploy --force-machines`
- Check app status: `fly status`

### ChatGPT Connector Won't Connect
- Verify URL is public & reachable: `curl https://<app-name>.fly.dev`
- Check Developer mode is enabled in Settings
- Try removing & re-adding connector (sometimes caches)
- Check browser console for CORS/SSL errors

## Notes

- All results returned as structured JSON for clarity (no hallucination)
- Tools are idempotent and side-effect-free
- No database, no state, fully stateless
- Ideal for energy domain demos, prototyping, and educational use
- Code is modular: add new tools by creating new functions in `tools/` and registering in `app.py`
