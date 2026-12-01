CREATE TABLE effect_seeds AS SELECT * FROM read_csv_auto('effects/seeds.csv',header=true);
CREATE TABLE function_effects AS SELECT * FROM read_csv_auto('effects/effects.csv',header=true);
-- Independent relational fixed point seeded by typed callsite facts.
CREATE TABLE sql_effects AS
WITH RECURSIVE fx(layer,function_id,effect) AS (
 SELECT DISTINCT l.layer,s.function_id,s.effect FROM effect_seeds s CROSS JOIN (VALUES ('static'),('possible')) l(layer)
 UNION
 SELECT x.layer,e.caller,x.effect FROM fx x JOIN function_edges e ON e.callee=x.function_id
 WHERE x.layer='possible' OR e.certainty='static'
) SELECT * FROM fx;
SELECT CASE WHEN count(*)=0 THEN 'effect fixed-point parity PASS' ELSE error('effect fixed point mismatch') END
FROM ((SELECT * FROM sql_effects EXCEPT SELECT * FROM function_effects)
 UNION ALL (SELECT * FROM function_effects EXCEPT SELECT * FROM sql_effects));
CREATE VIEW effect_witnesses AS
SELECT DISTINCT e.layer,e.function_id,e.effect,s.function_id AS source_function,s.path,s.line,s.block,s.ordinal,s.callee
FROM function_effects e JOIN (
 SELECT 'static' AS layer,root,node FROM static_reach UNION ALL SELECT 'possible',root,node FROM possible_reach
) r ON r.layer=e.layer AND r.root=e.function_id
JOIN effect_seeds s ON s.function_id=r.node AND s.effect=e.effect;
-- Candidate prioritization, not proof of ordering or same resource identity.
SELECT f.name,f.path,f.line,round(f.crap,2) AS crap,list(DISTINCT e.effect ORDER BY e.effect) AS effects
FROM global_risk f JOIN function_effects e ON e.function_id=f.id
WHERE e.layer='static' AND e.effect IN ('file_metadata','file_write','file_rename')
GROUP BY ALL HAVING count(DISTINCT e.effect)=3 ORDER BY crap DESC NULLS LAST;
