-- ============================================================================
-- FactoryIQ — Portfolio Analytical SQL Queries (MySQL 8.0)
-- ============================================================================

USE factoryiq;

-- Q1. Which simulated machines have the highest unplanned failure counts,
--     lowest MTBF, and highest downtime costs?
SELECT
    machine_id,
    machine_name,
    production_line,
    criticality,
    unplanned_failure_count,
    unplanned_downtime_hours,
    mtbf_hours,
    mttr_hours,
    total_downtime_cost_usd,
    total_maint_cost_usd
FROM vw_machine_performance
ORDER BY unplanned_failure_count DESC, total_downtime_cost_usd DESC;

-- Q2. Which production lines have the highest defect rates and lowest efficiency?
--     (Aggregated safely from pre-aggregated machine performance view)
SELECT
    production_line,
    COUNT(*) AS machine_count,
    SUM(total_planned_units) AS planned_units,
    SUM(total_actual_units) AS actual_units,
    ROUND(SUM(total_actual_units) / NULLIF(SUM(total_planned_units), 0) * 100, 2) AS efficiency_pct,
    SUM(total_units_inspected) AS units_inspected,
    SUM(total_defect_units) AS defect_units,
    ROUND(SUM(total_defect_units) / NULLIF(SUM(total_units_inspected), 0) * 100, 2) AS defect_rate_pct,
    SUM(unplanned_failure_count) AS unplanned_failures,
    ROUND(SUM(total_maint_cost_usd), 2) AS total_maint_cost_usd
FROM vw_machine_performance
GROUP BY production_line
ORDER BY defect_rate_pct DESC;

-- Q3. Preventive vs. Corrective Maintenance Cost Breakdown (SIMULATED)
SELECT
    maintenance_type,
    COUNT(*) AS total_work_orders,
    ROUND(SUM(labor_cost_usd), 2) AS total_labor_usd,
    ROUND(SUM(parts_cost_usd), 2) AS total_parts_usd,
    ROUND(SUM(total_cost_usd), 2) AS total_cost_usd,
    ROUND(AVG(total_cost_usd), 2) AS avg_cost_per_order_usd
FROM maintenance_records
GROUP BY maintenance_type
ORDER BY total_cost_usd DESC;

-- Q4. Where is unplanned production time being lost? (Top Failure Reasons — SIMULATED)
SELECT
    failure_reason,
    COUNT(*) AS event_count,
    ROUND(SUM(downtime_hours), 2) AS total_hours_lost,
    ROUND(AVG(repair_hours), 2) AS avg_repair_hours,
    ROUND(SUM(estimated_cost_usd), 2) AS estimated_cost_usd
FROM downtime_records
WHERE downtime_category = 'Unplanned Failure'
GROUP BY failure_reason
ORDER BY total_hours_lost DESC;

-- Q5. AI4I 2020 Benchmark Dataset — Failure Rate by Product Type & Wear Stage
SELECT
    product_type,
    wear_stage,
    total_observations,
    total_failures,
    failure_rate_pct,
    hdf_count,
    pwf_count,
    osf_count,
    twf_count
FROM vw_failure_analysis
ORDER BY failure_rate_pct DESC;

-- Q6. AI4I 2020 Benchmark Dataset — Sensor Profile: Failed vs. Normal Observations
SELECT
    machine_failure,
    COUNT(*) AS observations,
    ROUND(AVG(air_temp_k), 2) AS avg_air_temp_k,
    ROUND(AVG(process_temp_k), 2) AS avg_process_temp_k,
    ROUND(AVG(temp_diff_k), 2) AS avg_temp_diff_k,
    ROUND(AVG(rotational_speed_rpm), 1) AS avg_rpm,
    ROUND(AVG(torque_nm), 2) AS avg_torque_nm,
    ROUND(AVG(tool_wear_min), 1) AS avg_tool_wear_min,
    ROUND(AVG(power_w), 1) AS avg_power_w,
    ROUND(AVG(overstrain_index), 1) AS avg_overstrain_index
FROM machine_sensor_data
GROUP BY machine_failure;
