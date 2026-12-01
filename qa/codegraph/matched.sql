CREATE TABLE matched_summaries AS SELECT * FROM read_csv_auto('matched/summaries.csv',header=true);
CREATE TABLE matched_shortcuts AS SELECT * FROM read_csv_auto('matched/shortcuts.csv',header=true);
CREATE TABLE matched_value_pairs AS SELECT * FROM read_csv_auto('matched/matched_pairs.csv',header=true);
CREATE TABLE unmatched_only_pairs AS SELECT * FROM read_csv_auto('matched/unmatched_only.csv',header=true);
-- Independently derive shortcuts from each site's own argument and return links.
CREATE VIEW relational_shortcuts AS
SELECT DISTINCT a.src,r.dst,a.callsite
FROM provenance_edges a JOIN matched_summaries s ON a.dst=s.parameter
JOIN provenance_edges r ON r.src=s.return_slot AND r.callsite=a.callsite
WHERE a.kind='call_argument' AND r.kind='call_return';
SELECT CASE WHEN count(*)=0 THEN 'matched shortcut parity PASS' ELSE error('shortcut mismatch') END
FROM ((SELECT * FROM relational_shortcuts EXCEPT SELECT * FROM matched_shortcuts)
 UNION ALL (SELECT * FROM matched_shortcuts EXCEPT SELECT * FROM relational_shortcuts));
CREATE VIEW matched_local_edges AS
SELECT src,dst FROM provenance_edges WHERE kind NOT IN ('call_argument','call_return','capture')
UNION SELECT src,dst FROM matched_shortcuts;
CREATE VIEW relational_summary AS
WITH RECURSIVE reach(parameter,node) AS (
 SELECT id,id FROM provenance_nodes WHERE kind='parameter'
 UNION SELECT r.parameter,e.dst FROM reach r JOIN matched_local_edges e ON r.node=e.src
) SELECT r.parameter,r.node AS return_slot FROM reach r JOIN provenance_nodes n ON n.id=r.node WHERE n.kind='return_slot';
SELECT CASE WHEN count(*)=0 THEN 'summary fixed point PASS' ELSE error('summary mismatch') END
FROM ((SELECT * FROM relational_summary EXCEPT SELECT * FROM matched_summaries)
 UNION ALL (SELECT * FROM matched_summaries EXCEPT SELECT * FROM relational_summary));
CREATE VIEW relational_matched_pairs AS
WITH RECURSIVE reach(src,node) AS (
 SELECT DISTINCT src,src FROM provenance_edges WHERE kind='call_argument'
 UNION SELECT r.src,e.dst FROM reach r JOIN matched_local_edges e ON r.node=e.src
) SELECT DISTINCT r.src,r.node AS dst FROM reach r
JOIN provenance_edges e ON e.dst=r.node AND e.kind='call_return'
JOIN provenance_nodes a ON a.id=r.src JOIN provenance_nodes b ON b.id=r.node AND a.function_id=b.function_id;
SELECT CASE WHEN count(*)=0 THEN 'matched argument/result parity PASS' ELSE error('matched pair mismatch') END
FROM ((SELECT * FROM relational_matched_pairs EXCEPT SELECT * FROM matched_value_pairs)
 UNION ALL (SELECT * FROM matched_value_pairs EXCEPT SELECT * FROM relational_matched_pairs));
SELECT count(*) AS summaries FROM matched_summaries;
SELECT count(*) AS shortcuts FROM matched_shortcuts;
SELECT count(*) AS matched_pairs FROM matched_value_pairs;
SELECT count(*) AS unmatched_only FROM unmatched_only_pairs;
