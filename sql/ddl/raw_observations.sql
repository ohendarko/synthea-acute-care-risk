CREATE EXTERNAL TABLE IF NOT EXISTS raw_observations (
  `date` string, `patient` string, `encounter` string, `category` string, `code` string,
  `description` string, `value` string, `units` string, `type` string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES ('separatorChar' = ',', 'quoteChar' = '"', 'escapeChar' = '\\')
LOCATION 's3://${DATA_BUCKET}/${PREFIX}raw/observations/'
TBLPROPERTIES ('skip.header.line.count' = '1');
