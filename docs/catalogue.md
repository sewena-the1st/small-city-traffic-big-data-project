# Phase 4 source catalogue

The source configuration specifies the four independent acquisition patterns. Observed values, retrieval times, field-level distributions and integrity hashes are in the profile and manifest. [Configuration](../configs/sources.yaml) · [Profile](../outputs/reports/source-profile.json) · [Manifest](../data/manifests/source-manifest.json)

## UCI Metro Interstate Traffic Volume

`uci_metro_interstate` is a historical file snapshot for westbound I-94 at Minnesota DOT ATR 301. The station and direction are dataset-level context. The CSV has neither a road segment identifier nor a direction column. The reported grain is one hourly count with weather attributes, with repeated timestamps possible when weather records differ. Treat the original hour as a candidate observation key within this fixed source, subject to the repeated-hour and conflict evidence. UCI describes the dates as local CST. The strings have no offset, so retain the parsed local representation and defer UTC conversion and DST handling. `None` in the holiday field means no holiday. The data are a historical archive with no verified refresh cadence. CC BY 4.0 permits reuse with attribution. [Official UCI dataset and terms](https://archive.ics.uci.edu/dataset/492/metro+interstate+traffic+volume)

## Open-Meteo Historical Weather API

`open_meteo_historical` uses the Historical Weather archive endpoint with ERA5-Land, hourly temperature and precipitation, GMT, coordinates 44.95 and −93.15 in the Twin Cities area and June 1–3, 2018 inclusive. The overlap provides a useful independent weather sample. The location is an approximate study point with a model grid cell at roughly 0.1° resolution. Grid-cell coordinates are not station coordinates. Hours use the zero offset in the response. All 72 precipitation values were null in the profiled response. Preserve these nulls as missing values. The archive continues to extend and can revise historical data, so preserve the exact response hash and retrieval time. Data are CC BY 4.0 with attribution and the free endpoint is subject to noncommercial and rate limits. [Official archive parameters](https://open-meteo.com/en/docs/historical-weather-api) · [API terms](https://open-meteo.com/en/terms)

## NYC TLC Yellow Taxi trip records

`nyc_tlc_trips` selects the January 2024 Yellow Taxi monthly Parquet release. TLC publishes month-labelled files and documents possible revisions. Treat the pickup/drop-off dates as original offset-free meter times. Timestamp normalization remains pending. Pickup and drop-off location IDs represent taxi zones with zone-level precision. The file has no direct coordinates or guaranteed unique trip ID. In the data dictionary, trip distance is in miles and itemized fares are in dollars. Vendor, rate, payment and airport fields are codes or fees as defined by the dictionary. Passenger count and store-and-forward are reported by providers. Publication allows acquisition but specific redistribution terms for this snapshot remain UNKNOWN. [Official TLC file list](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Yellow taxi dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)

The distinct-record plan uses complete ordered source tuples, with vendor, both timestamps and both zone IDs required, positive duration and pickup in the selected month. Equal tuples collapse conservatively. Different records can have the same tuple, and revisions can change tuple values. Ineligible original rows remain available for quality work. If January does not meet the batch target, profile February Yellow Taxi and deduplicate across both releases.

## KITTI Object Detection

`kitti_object_detection` selects the fixed 2012 object detection training split. Official benchmark documentation describes color PNG images and object labels from the Karlsruhe area, rural roads and highways. Image IDs have no usable temporal join grain in this project. The controlled manifest grain is one training image ID with its label, when supplied. The benchmark uses CC BY-NC-SA 3.0, and downloading requires registration and purpose disclosure. Project release excludes restricted bytes. Authorized files or instructor approval of an equivalent are pending. [Controlled KITTI access](kitti-access.md) [Official benchmark](https://www.cvlibs.net/datasets/kitti/eval_object.php) · [Copyright](https://www.cvlibs.net/datasets/kitti/) · [Access policy](https://www.cvlibs.net/datasets/kitti/user_login.php)

## Join and scale decisions

No cross-source join is enabled. UCI and Open-Meteo overlap in time, but UCI offset/DST handling and site-to-grid compatibility are unresolved and weather variable meanings differ. TLC trip demand and UCI road-counter traffic remain separate. KITTI supplies independent controlled imagery.

Use UCI for the 10,000-real-record functional test. Its valid parsed source hours support planning for a 10,000-event replay, pending a documented timezone rule and repeated-hour policy. Use independently observed eligible distinct TLC tuples for the million-record batch target. Synthetic anomalies remain separate from real-source scale counts. [AC01 evidence](../evidence/AC01/README.md)


## UCI observed field profile

| field | source_name | source_type | raw_type | normalized_type | unit | nullable | missing_tokens | min_value | max_value | timezone_semantics | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| holiday | uci_metro_interstate | file | CSV text | string | ? | False | {} | Christmas Day | Washingtons Birthday | not_applicable | US national and regional holidays; None means no holiday |
| temp | uci_metro_interstate | file | CSV text | float | K | False | {} | 0.0 | 310.07 | not_applicable | Hourly average air temperature |
| rain_1h | uci_metro_interstate | file | CSV text | float | mm | False | {} | 0.0 | 9831.3 | not_applicable | Rain amount in the hour |
| snow_1h | uci_metro_interstate | file | CSV text | float | mm | False | {} | 0.0 | 0.51 | not_applicable | Snow amount in the hour |
| clouds_all | uci_metro_interstate | file | CSV text | integer | % | False | {} | 0 | 100 | not_applicable | Cloud coverage |
| weather_main | uci_metro_interstate | file | CSV text | string | ? | False | {} | Clear | Thunderstorm | not_applicable | Broad weather class |
| weather_description | uci_metro_interstate | file | CSV text | string | ? | False | {} | SQUALLS | very heavy rain | not_applicable | More specific weather description |
| date_time | uci_metro_interstate | file | CSV text | timestamp | ? | False | {} | 2012-10-02 09:00:00 | 2018-09-30 23:00:00 | UNKNOWN | Original offset-free hour; described as local CST by UCI |
| traffic_volume | uci_metro_interstate | file | CSV text | integer | vehicles/hour | False | {} | 0 | 7280 | not_applicable | Westbound traffic count at ATR 301 |

The June 2018 Open-Meteo window overlaps 84 UCI rows across 71 distinct original hours. Counts and profiles preserve each source's own timeline. [Repeated-hour evidence](../evidence/AC01/profile-run/phase4-20261216-final/uci-repeated-hours.txt)

## NYC TLC observed snapshot and storage

The January release contains 2,964,624 rows in 3 row groups. The compressed file is 49,961,641 bytes. At replication 2, raw storage is at least 99,923,282 bytes before derived files and filesystem overhead. The timestamps include 18 out-of-period pickups. Preserve anomalous timestamps, negative fares and nulls for quality review. [Schema](../evidence/AC01/profile-run/phase4-20261216-final/nyc-tlc-schema.txt) ? [Counts](../evidence/AC01/profile-run/phase4-20261216-final/nyc-tlc-counts.txt)
