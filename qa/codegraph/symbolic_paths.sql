CREATE TABLE symbolic_results AS SELECT * FROM read_csv_auto('symbolic-paths/results.csv',header=true,types={'raw_lo':'HUGEINT','raw_hi':'HUGEINT'});
CREATE TABLE symbolic_points AS SELECT * FROM read_csv_auto('symbolic-paths/points.csv',header=true,types={'raw':'HUGEINT'});
CREATE TABLE symbolic_path_edges AS SELECT * FROM read_csv_auto('symbolic-paths/paths.csv',header=true);
SELECT CASE WHEN count(*)=0 THEN 'symbolic site coverage PASS' ELSE error('symbolic site mismatch') END
FROM ((SELECT function,value FROM field_flow_operations WHERE may_wrap EXCEPT SELECT function,value FROM symbolic_results)
UNION ALL (SELECT function,value FROM symbolic_results EXCEPT SELECT function,value FROM field_flow_operations WHERE may_wrap));
SELECT CASE WHEN count(*)=0 THEN 'symbolic path edge identity PASS' ELSE error('invalid path edge') END
FROM symbolic_path_edges p LEFT JOIN cfg c ON c.function_id=p.function AND c.src=p.src AND c.dst=p.dst WHERE c.function_id IS NULL;
SELECT CASE WHEN count(*)=0 THEN 'symbolic safe and budget disposition PASS' ELSE error('unsafe disposition') END
FROM symbolic_results WHERE (status='SAFE_IN_COMPLETE_MODEL' AND (cutoffs<>0 OR hits<=0 OR raw_lo IS NULL OR raw_hi IS NULL OR raw_lo< -(1::HUGEINT << (bits-1)) OR raw_hi>(1::HUGEINT << (bits-1))-1))
OR (status='UNKNOWN_BUDGET' AND cutoffs=0) OR (status='UNREACHED_IN_MODEL' AND (cutoffs<>0 OR hits<>0));
SELECT CASE WHEN count(*)=0 THEN 'symbolic concrete operand arithmetic PASS' ELSE error('invalid operand witness') END
FROM symbolic_points WHERE raw<>CASE op WHEN 'add' THEN lhs::HUGEINT+rhs::HUGEINT WHEN 'sub' THEN lhs::HUGEINT-rhs::HUGEINT WHEN 'mul' THEN lhs::HUGEINT*rhs::HUGEINT END
OR raw BETWEEN -(1::HUGEINT << (bits-1)) AND (1::HUGEINT << (bits-1))-1;
SELECT CASE WHEN count(*)=0 THEN 'symbolic witness coverage PASS' ELSE error('witness coverage mismatch') END
FROM ((SELECT function,value FROM symbolic_results WHERE status='ABSTRACT_WITNESS' EXCEPT SELECT function,value FROM symbolic_points)
UNION ALL (SELECT function,value FROM symbolic_points EXCEPT SELECT function,value FROM symbolic_results WHERE status='ABSTRACT_WITNESS'));
SELECT first_status,status,count(*) FROM symbolic_results GROUP BY ALL ORDER BY ALL;
SELECT function,line,op,raw_lo,raw_hi,hits FROM symbolic_results WHERE status='SAFE_IN_COMPLETE_MODEL' ORDER BY function,line;
