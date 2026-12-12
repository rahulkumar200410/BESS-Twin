# BOM price sensitivity (dated)

Listings read on 2026-12-06. Listings are not quotes: price and stock are as shown on the page that day, quantity 1, shipping excluded.

| Item | Supplier | Price shown | GST | Comparable incl. GST | Stock when read |
|---|---|---:|---|---:|---|
| Molicel P28A cell | [Indian Hobby Center](https://www.indianhobbycenter.com/products/molicel-inr-18650-p28a) | ₹397.00 | incl. | ₹397.00 | listed (stock not confirmed) |
| Molicel P28A cell | [Hubtronics](https://hubtronics.in/molicel-inr18650-p28a) | ₹388.98 | +18 % | ₹459.00 | listed (stock not confirmed) |
| Molicel P28A cell | [Zbotic](https://zbotic.in/shop/brand/molicel/) | ₹424.80 | incl. | ₹424.80 | out of stock when read |
| BQ7692006PW AFE IC (part of the BMS line) | [DigiKey India](https://www.digikey.in/en/products/detail/texas-instruments/BQ7692006PW/4896186) | ₹402.56 | +18 % | ₹475.02 | 257 in stock when read |
| BQ7692006PW AFE IC (part of the BMS line) | [DNA Technology](https://www.dnatechindia.com/bq7692006pw-battery-monitor-ic-buy-in-india.html) | ₹497.24 | incl. | ₹497.24 | 1 in stock when read |

Model estimate per P28A cell: ₹427.50 (EST). Listings: ₹397.00–₹459.00 incl. GST.

## Historical estimate (unchanged)

| | Module | Installed (dedicated loop) |
|---|---:|---:|
| R-B (Cu-Ni) | ₹18,216 | ₹21,541 |
| R-C (Ni) | ₹17,148 | ₹20,473 |
| Premium R-B over R-C | ₹1,068 | |

## What the listings change

* R-B stays within the ₹19,000 module budget while a P28A cell costs at most **₹466.70 incl. GST** (other lines at the model estimate).
* The cheapest listing (₹397.00) leaves ₹1,393 of budget; the dearest (₹459.00) leaves ₹153.
* The R-B premium over R-C depends only on the busbar line: ₹534–₹2,138 for busbar prices at 0.5×–2× the estimate. No busbar listing was found; the busbar line stays EST.
* The simulated advantage bought by the premium is about 1.12 °C lower peak at 40 °C with no change of requirement status (SIM). Whether that margin is worth the premium is a buyer question, not answered here.

## Grid (module cost, ₹)

| Cell ₹ (source) | Other lines | Busbar | R-B | R-C | Premium | R-B ≤ budget |
|---|---:|---:|---:|---:|---:|---|
| 427.50 (model) | ×0.7 | ×0.5 | 14,984 | 14,450 | 534 | yes |
| 427.50 (model) | ×0.7 | ×1.0 | 15,816 | 14,747 | 1,069 | yes |
| 427.50 (model) | ×0.7 | ×2.0 | 17,479 | 15,341 | 2,138 | yes |
| 427.50 (model) | ×1.0 | ×0.5 | 17,386 | 16,851 | 535 | yes |
| 427.50 (model) | ×1.0 | ×1.0 | 18,217 | 17,148 | 1,069 | yes |
| 427.50 (model) | ×1.0 | ×2.0 | 19,880 | 17,742 | 2,138 | no |
| 427.50 (model) | ×1.3 | ×0.5 | 19,787 | 19,252 | 535 | no |
| 427.50 (model) | ×1.3 | ×1.0 | 20,618 | 19,549 | 1,069 | no |
| 427.50 (model) | ×1.3 | ×2.0 | 22,281 | 20,143 | 2,138 | no |
| 397.00 (listing) | ×0.7 | ×0.5 | 14,374 | 13,840 | 534 | yes |
| 397.00 (listing) | ×0.7 | ×1.0 | 15,206 | 14,137 | 1,069 | yes |
| 397.00 (listing) | ×0.7 | ×2.0 | 16,869 | 14,731 | 2,138 | yes |
| 397.00 (listing) | ×1.0 | ×0.5 | 16,776 | 16,241 | 535 | yes |
| 397.00 (listing) | ×1.0 | ×1.0 | 17,607 | 16,538 | 1,069 | yes |
| 397.00 (listing) | ×1.0 | ×2.0 | 19,270 | 17,132 | 2,138 | no |
| 397.00 (listing) | ×1.3 | ×0.5 | 19,177 | 18,642 | 535 | no |
| 397.00 (listing) | ×1.3 | ×1.0 | 20,008 | 18,939 | 1,069 | no |
| 397.00 (listing) | ×1.3 | ×2.0 | 21,671 | 19,533 | 2,138 | no |
| 424.80 (listing) | ×0.7 | ×0.5 | 14,930 | 14,396 | 534 | yes |
| 424.80 (listing) | ×0.7 | ×1.0 | 15,762 | 14,693 | 1,069 | yes |
| 424.80 (listing) | ×0.7 | ×2.0 | 17,425 | 15,287 | 2,138 | yes |
| 424.80 (listing) | ×1.0 | ×0.5 | 17,332 | 16,797 | 535 | yes |
| 424.80 (listing) | ×1.0 | ×1.0 | 18,163 | 17,094 | 1,069 | yes |
| 424.80 (listing) | ×1.0 | ×2.0 | 19,826 | 17,688 | 2,138 | no |
| 424.80 (listing) | ×1.3 | ×0.5 | 19,733 | 19,198 | 535 | no |
| 424.80 (listing) | ×1.3 | ×1.0 | 20,564 | 19,495 | 1,069 | no |
| 424.80 (listing) | ×1.3 | ×2.0 | 22,227 | 20,089 | 2,138 | no |
| 459.00 (listing) | ×0.7 | ×0.5 | 15,614 | 15,080 | 534 | yes |
| 459.00 (listing) | ×0.7 | ×1.0 | 16,446 | 15,377 | 1,069 | yes |
| 459.00 (listing) | ×0.7 | ×2.0 | 18,109 | 15,971 | 2,138 | yes |
| 459.00 (listing) | ×1.0 | ×0.5 | 18,016 | 17,481 | 535 | yes |
| 459.00 (listing) | ×1.0 | ×1.0 | 18,847 | 17,778 | 1,069 | yes |
| 459.00 (listing) | ×1.0 | ×2.0 | 20,510 | 18,372 | 2,138 | no |
| 459.00 (listing) | ×1.3 | ×0.5 | 20,417 | 19,882 | 535 | no |
| 459.00 (listing) | ×1.3 | ×1.0 | 21,248 | 20,179 | 1,069 | no |
| 459.00 (listing) | ×1.3 | ×2.0 | 22,911 | 20,773 | 2,138 | no |

Excluded: shipping, import duty (DigiKey), assembly labour, test, enclosure tooling; host-loop cost and parasitic power unknown.
