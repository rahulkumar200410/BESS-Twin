# Processed public data (small, committed)

| File | From | Licence | Made by |
|---|---|---|---|
| `airlab_flights_1s.csv.gz` | CMU AirLab, "Data Collected with Package Delivery Quadcopter Drone", doi:10.1184/R1/12683453 v1; paper Rodrigues et al., Sci. Data 8, 155 (2021), doi:10.1038/s41597-021-00930-x | CC BY 4.0 (attribution: Rodrigues T.A. et al., Carnegie Mellon University; see the dataset README for the full author list) | `python3 datasets/airlab_flights.py` |
| `airlab_flight_summary.csv` | same, one row per route flight (R1-R7) | CC BY 4.0 | same |
| `airlab_meta.json` | SHA-256 of the downloaded files, session counts, sign convention, binning | - | same |

Raw downloads go to `datasets/raw/airlab/` (git-ignored, about 41 MB). Only the 196 route flights are used; 4 hover tests and 9 ground tests are counted and left out. Power is V x I (current is positive while discharging in `flights/*.csv`, unlike the ROS convention in the README), integrated into energy-preserving 1-s bins, with idle below 50 W trimmed.
