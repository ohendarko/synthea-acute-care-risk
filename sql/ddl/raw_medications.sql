CREATE EXTERNAL TABLE IF NOT EXISTS raw_medications (
  `start` string, `stop` string, `patient` string, `payer` string, `encounter` string,
  `code` string, `description` string, `base_cost` string, `payer_coverage` string,
  `dispenses` string, `totalcost` string, `reasoncode` string, `reasondescription` string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES ('separatorChar' = ',', 'quoteChar' = '"', 'escapeChar' = '\\')
LOCATION 's3://${DATA_BUCKET}/${PREFIX}raw/medications/'
TBLPROPERTIES ('skip.header.line.count' = '1');
