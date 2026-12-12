# BESS-Twin business case: evidence behind slide 11 (12 Dec 2026)

Every figure below comes from a public source, read on 12 Dec 2026, linked in the last column. Prices and adoption for BESS-Twin itself are **hypotheses** until the validation plan on slide 11 has run. We have no supplier quote and no paying customer yet; this page says what the public evidence supports and what it does not.

## 1. Why someone would pay: the problem is expensive

| Evidence | Figure | Source |
|---|---|---|
| Cost of the data a battery simulation needs | One cell characterised in-house ≈ €10,000 and 30 days; a lab-measured cell-data platform costs €4,900 a year (enterprise from €29,900) | [Batemo Insights](https://www.batemo.com/ja/?p=132836), [Batemo pricing (DE)](https://www.batemo.com/de/?p=132836) |
| Cost of a simulation licence | Simscape Battery US$1,585 a year (commercial, individual), plus Simulink US$1,585 and Simscape US$1,050; academic US$330 each | [MathWorks commercial annual](https://www.mathworks.com/store/products/standard/annual/ML), [MathWorks academic annual](https://www.mathworks.com/store/products/academic/annual/ML) |
| Large firms vs small ones | Lucid spent years and about £10 M collecting test data for its battery simulations; start-ups cannot | [EEPower](https://eepower.com/industry-articles/ev-designers-toolbox-virtual-battery-prototyping/) |
| Late discovery is real | Wisconsin Racing's FSAE pack hit the 60 °C limit at 80 kW and the car was cut to 20 kW | [UW–Madison senior design](https://seniordesign.me.wisc.edu/2023/03/07/formula-e) |

**What BESS-Twin replaces:** a ₹0 browser tool for the design check, and a one-day bench calibration (₹2,300–5,400 of parts per cell type, deck slide 11) instead of a €10,000, 30-day characterisation. It does not replace a full physics model or a certification test; it tells a team which design is worth building and testing.

## 2. Who buys: the market in India

| Segment | Size signal | Source |
|---|---|---|
| Drones | India's drone market: US$1,219.7 M in 2025; 38,500+ registered drones and 39,890 certified pilots (Feb 2026) | [IBEF](https://www.ibef.org/blogs/india-s-drone-ecosystem-from-policy-push-to-commercial-adoption), [PIB, 17 Feb 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/feb/doc2026217793801.pdf) |
| Drone batteries | US$48.6 M (2025) → US$74.4 M (2030) | [MarketsandMarkets](https://www.marketsandmarkets.com/Market-Reports/geography/drone-battery-market/India) |
| Import dependence | India imports 50–60 % of critical drone components; cells and packs are among the most-imported parts | [Kotak MF, Apr 2026](https://www.kotakmf.com/Information/blogs/india-drone-revolution), [YourStory, Jul 2026](https://yourstory.com/2026/07/dreamfly-innovations-drone-batteries-india) |
| Policy money | Drone PLI ₹120 crore (completed); Mission Drone Shakti ₹1,600–1,800 crore proposed, PLI 2.0 reportedly over ₹1,000 crore | [Kotak MF](https://www.kotakmf.com/Information/blogs/india-drone-revolution), [Business Standard](https://www.business-standard.com/industry/news/govt-needs-to-expand-pli-scheme-to-make-india-global-drone-hub-report-124052101084_1.html) |
| EV packs | Draft Battery Pack Aadhaar (MoRTH, 30 Dec 2025): a 21-character ID for every EV battery pack (L, M, N categories) and larger industrial batteries, with data uploaded to a government portal | [MoRTH draft](https://morth.nic.in/sites/default/files/Battery%20Pack%20Aadhaar%20Guideline_30122025.pdf), [pv magazine India](https://www.pv-magazine-india.com/2026/01/05/india-introduces-battery-aadhaar-system-to-track-ev-batteries-across-lifecycle) |

Drone batteries are not named in the Battery Pack Aadhaar draft; the policy pull applies to the EV-pack start-ups in our user list, not to the drone case.

## 3. Pricing against the anchors

| Tier (hypothesis) | Price | Nearest public anchor | Ratio |
|---|---|---|---|
| Free: students, colleges | ₹0 | MATLAB + Simscape Battery academic, US$660 a year | — |
| Team | ₹10–20k a year | — | — |
| Start-up seat | ₹28.5–57k a year | Simscape Battery commercial alone, US$1,585 ≈ ₹1.5 lakh a year (at ₹95/US$) | 0.2–0.4× |
| Calibration | ₹25k per cell type | In-house characterisation ≈ €10,000 ≈ ₹10 lakh (at ₹100/€) | ≈ 1/40 |

The calibration service is not the same product as Batemo's full characterisation (nine parameters from seven short tests, not a full physics model), so the ratio shows the price is plausible, not that the two are equal.

## 4. Unit economics (estimates)

* **Software tiers:** the tool is one static HTML file on GitHub Pages; hosting is ₹0 and a new user costs nothing to serve. Support time is the real cost and is not yet measured.
* **Calibration service:** ₹25,000 price against ₹2,300–5,400 of bench parts per cell type (deck slide 11): 78–91 % before labour, equipment and support. If a team has no bench, a commercial battery cycler costs ₹200–500 an hour and an impedance measurement ₹700–2,800 a sample at one Indian research facility ([TCG CREST RISE price list](https://www.tcgcrest.org/wp-content/uploads/2023/05/RISE-Services.pdf)).
* **Module BOM:** P28A cell listings on 12 Dec 2026, quantity 1, incl. GST: ₹397.00 ([Indian Hobby Center](https://www.indianhobbycenter.com/products/molicel-inr-18650-p28a)), ₹459.00 ([Hubtronics](https://hubtronics.in/molicel-inr18650-p28a)), ₹424.80, out of stock ([Zbotic](https://zbotic.in/shop/brand/molicel/)); unchanged since 6 Dec. Volume listings abroad fall to US$4.15 at 1,000 cells ([18650 Battery Store](https://18650batterystore.com/products/molicel-p28a)) before shipping, duty and GST. R-B stays inside the ₹19,000 module budget while a cell costs at most ₹466.70 (`tables_bom_sensitivity.md`).

## 5. What is still missing, and how we close it

| Gap | Next step | By |
|---|---|---|
| No supplier quote | Ask two Indian distributors for a written quote for 20 and 200 P28A cells (price, GST, lead time) | before the finale |
| No user evidence | Remote test (`docs/usertest.html`) with 5–10 users; report raw counts | before the finale |
| Price acceptance unknown | Van Westendorp questions (slide 11, step 3) | W6 |
| Calibration demand unknown | One pilot calibration with an eBAJA or drone team | W7 |
