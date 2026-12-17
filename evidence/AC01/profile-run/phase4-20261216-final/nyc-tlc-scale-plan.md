# Yellow Taxi scale plan

January 2024 returned 2964624 rows and 49961641 bytes. The eligible distinct count is 2963736. Collapse equal typed source tuples after filtering to January pickups with increasing timestamps and non-null vendor and zone IDs. Preserve ineligible and duplicate originals for quality assessment. If below 1,000,000, profile February 2024 Yellow Taxi and deduplicate across months. Budget at least twice the sum of selected compressed file sizes for raw HDFS replication, plus a separately measured working and output allowance.
