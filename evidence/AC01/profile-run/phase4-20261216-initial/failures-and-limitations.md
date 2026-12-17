# Outcomes

- uci_metro_interstate — malformed. UCI describes local CST but does not specify DST or offset handling. Segment ID and direction columns are absent from the expected schema. Unexpected Content-Type ''
- open_meteo_historical — valid. Historical reanalysis rather than station readings. No verified spatial correspondence with ATR 301. 
- nyc_tlc_trips — malformed. No guaranteed unique trip ID. No timezone offset in documented datetime fields. Out-of-period and invalid source records must be preserved for quality assessment. Unexpected Content-Type 'binary/octet-stream'
- kitti_object_detection — blocked. Requires user-provided authorized files or instructor approval for an equivalent. 
