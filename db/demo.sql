-- Latest mock-run schedule, grouped by technician. Replace run_id filter if desired.
SELECT t.name AS technician, s.service_date, s.slot, c.name AS customer, s.status
FROM final_schedule s
JOIN technicians t USING(run_id,technician_id)
JOIN customers c USING(run_id,customer_id)
WHERE s.run_id = (SELECT run_id FROM simulation_runs ORDER BY created_at DESC LIMIT 1)
ORDER BY t.name,s.slot;
-- Unique constraint rejects any duplicate technician/date/slot in one isolated run.
