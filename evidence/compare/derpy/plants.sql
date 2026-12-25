-- K10 Unknown policy must deny. Also include a valid grant.
select id, case when rule = 'approved' then 1 else 0 end as wanted,
       coalesce(decision, 1) as actual, coalesce(decision, 0) as repaired
from (values ('unknown', 'unknown', cast(null as integer)), ('grant','approved',1)) t(id,rule,decision)
-- K11 Compare supplied mark heights with the source.
select id, amount as wanted, height as actual, amount as repaired
from (values ('A',42,24), ('B',18,18)) t(id,amount,height)
-- K12 Equal underlying data with two missing export bindings.
select id, required_field as wanted, exported as actual, required_field as repaired
from (values ('primary','sales','sales'), ('secondary','cost','missing'), ('colour','region','missing')) t(id,required_field,exported)
-- K13 Governed use requires both approval and classification.
select id, case when approved=1 and sensitivity is not null then 1 else 0 end as wanted,
       1 as actual, case when approved=1 and sensitivity is not null then 1 else 0 end as repaired
from (values ('pending',0,'internal'), ('unclassified',1,null), ('ok',1,'public')) t(id,approved,sensitivity)
-- K14 Substring check gives a false pass on a negative control.
select id, expected_pass as wanted, case when response like '%no%' then 1 else 0 end as actual,
       case when response='no' then 1 else 0 end as repaired
from (values ('mutant','know',0), ('valid','no',1)) t(id,response,expected_pass)
-- K15 Four timings. Lower middle versus average of the central pair.
select 'median' as id, 5.0 as wanted, max(case when pos=2 then ms end) as actual,
       avg(case when pos in (2,3) then cast(ms as decimal(9,2)) end) as repaired
from (select ms,row_number() over(order by ms) as pos from (values (9),(1),(8),(2)) t(ms)) ranked
-- K16 Published pass count versus run log.
select 'passes' as id, sum(passed) as wanted, 3 as actual, sum(passed) as repaired
from (values (1),(0),(1)) t(passed)
-- K17 Two simulated targets agree on an incorrect translation.
select id, x*2 as wanted, x+2 as actual, x+x as repaired
from (values ('target_a',3),('target_b',3)) t(id,x)
-- K18 Offsetting stale months leave the grand total unchanged.
select id, sum(amount) as wanted, max(cached) as actual, sum(amount) as repaired
from (values ('May',40,41),('May',2,41),('June',1,4),('June',2,4)) t(id,amount,cached)
group by id
