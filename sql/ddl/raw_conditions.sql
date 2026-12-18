CREATE EXTERNAL TABLE IF NOT EXISTS raw_conditions (
  `start` string, `stop` string, `patient` string, `encounter` string,
  `system` string, `code` string, `description` string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES ('separatorChar' = ',', 'quoteChar' = '"', 'escapeChar' = '\\')
LOCATION 's3://${DATA_BUCKET}/${PREFIX}raw/conditions/'
TBLPROPERTIES ('skip.header.line.count' = '1');
