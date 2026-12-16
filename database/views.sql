-- ============================================================================
-- FactoryIQ — Analytical SQL Views (MySQL 8.0)
--
-- IMPORTANT JOIN DESIGN:
--   Every view that combines multiple operational fact tables pre-aggregates
--   each fact table to `machine_id` inside its own subquery/CTE BEFORE joining
--   to `machines`. This prevents fan-out (join multiplication) of production,
--   downtime, maintenance, or defect totals.
-- ============================================================================

USE factoryiq;

-- ----------------------------------------------------------------------------
-- VIEW 1: Machine Performance Overview (SIMULATED operational fleet)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_machine_performance AS
WITH prod_agg AS (
    SELECT
        machine_id,
        SUM(scheduled_hours) AS total_scheduled_hours,
        SUM(actual_run_hours) AS total_run_hours,
        SUM(planned_units) AS total_planned_units,
        SUM(actual_units) AS total_actual_units
    FROM production_records
    GROUP BY machine_id
),
dt_agg AS (
    SELECT
        machine_id,
        SUM(downtime_hours) AS total_downtime_hours,
        SUM(CASE WHEN downtime_category = 'Unplanned Failure' THEN 1 ELSE 0 END) AS unplanned_failure_count,
        SUM(CASE WHEN downtime_category = 'Unplanned Failure' THEN downtime_hours ELSE 0 END) AS unplanned_downtime_hours,
        AVG(CASE WHEN downtime_category = 'Unplanned Failure' THEN repair_hours ELSE NULL END) AS mttr_hours,
        SUM(estimated_cost_usd) AS total_downtime_cost_usd
    FROM downtime_records
    GROUP BY machine_id
),
maint_agg AS (
    SELECT
        machine_id,
        COUNT(*) AS maintenance_work_orders,
        SUM(CASE WHEN maintenance_type = 'Corrective' THEN total_cost_usd ELSE 0 END) AS corrective_maint_cost_usd,
        SUM(CASE WHEN maintenance_type = 'Preventive' THEN total_cost_usd ELSE 0 END) AS preventive_maint_cost_usd,
        SUM(total_cost_usd) AS total_maint_cost_usd
    FROM maintenance_records
    GROUP BY machine_id
),
qc_agg AS (
    SELECT
        machine_id,
        SUM(units_inspected) AS total_units_inspected,
        SUM(defect_units) AS total_defect_units
    FROM quality_inspections
    GROUP BY machine_id
)
SELECT
    m.machine_id,
    m.machine_name,
    m.production_line,
    m.machine_type,
    m.install_year,
    m.criticality,
    m.hourly_downtime_cost_usd,
    m.inspection_cost_usd,
    COALESCE(p.total_scheduled_hours, 0) AS total_scheduled_hours,
    COALESCE(p.total_run_hours, 0) AS total_run_hours,
    COALESCE(p.total_planned_units, 0) AS total_planned_units,
    COALESCE(p.total_actual_units, 0) AS total_actual_units,
    ROUND(COALESCE(p.total_actual_units, 0) / NULLIF(p.total_planned_units, 0) * 100, 2) AS production_efficiency_pct,
    ROUND(COALESCE(p.total_run_hours, 0) / NULLIF(p.total_scheduled_hours, 0) * 100, 2) AS machine_utilisation_pct,
    COALESCE(d.unplanned_failure_count, 0) AS unplanned_failure_count,
    COALESCE(d.total_downtime_hours, 0) AS total_downtime_hours,
    COALESCE(d.unplanned_downtime_hours, 0) AS unplanned_downtime_hours,
    ROUND(COALESCE(d.total_downtime_hours, 0) / NULLIF(p.total_scheduled_hours, 0) * 100, 2) AS downtime_rate_pct,
    ROUND(COALESCE(p.total_run_hours, 0) / NULLIF(d.unplanned_failure_count, 0), 2) AS mtbf_hours,
    ROUND(d.mttr_hours, 2) AS mttr_hours,
    COALESCE(d.total_downtime_cost_usd, 0) AS total_downtime_cost_usd,
    COALESCE(mt.maintenance_work_orders, 0) AS maintenance_work_orders,
    COALESCE(mt.corrective_maint_cost_usd, 0) AS corrective_maint_cost_usd,
    COALESCE(mt.preventive_maint_cost_usd, 0) AS preventive_maint_cost_usd,
    COALESCE(mt.total_maint_cost_usd, 0) AS total_maint_cost_usd,
    COALESCE(q.total_units_inspected, 0) AS total_units_inspected,
    COALESCE(q.total_defect_units, 0) AS total_defect_units,
    ROUND(COALESCE(q.total_defect_units, 0) / NULLIF(q.total_units_inspected, 0) * 100, 2) AS defect_rate_pct,
    m.data_source
FROM machines m
LEFT JOIN prod_agg p ON m.machine_id = p.machine_id
LEFT JOIN dt_agg d ON m.machine_id = d.machine_id
LEFT JOIN maint_agg mt ON m.machine_id = mt.machine_id
LEFT JOIN qc_agg q ON m.machine_id = q.machine_id;

-- ----------------------------------------------------------------------------
-- VIEW 2: Production Efficiency by Line & Month (SIMULATED)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_production_efficiency AS
SELECT
    production_line,
    DATE_FORMAT(production_date, '%Y-%m') AS year_month_str,
    COUNT(DISTINCT machine_id) AS active_machines,
    SUM(scheduled_hours) AS scheduled_hours,
    SUM(actual_run_hours) AS actual_run_hours,
    SUM(planned_units) AS planned_units,
    SUM(actual_units) AS actual_units,
    ROUND(SUM(actual_units) / NULLIF(SUM(planned_units), 0) * 100, 2) AS production_efficiency_pct,
    ROUND(SUM(actual_run_hours) / NULLIF(SUM(scheduled_hours), 0) * 100, 2) AS machine_utilisation_pct
FROM production_records
GROUP BY production_line, DATE_FORMAT(production_date, '%Y-%m');

-- ----------------------------------------------------------------------------
-- VIEW 3: AI4I Sensor Failure Analysis (BENCHMARK DATASET — Strictly Separate)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_failure_analysis AS
SELECT
    product_type,
    wear_stage,
    COUNT(*) AS total_observations,
    SUM(machine_failure) AS total_failures,
    ROUND(AVG(machine_failure) * 100, 2) AS failure_rate_pct,
    SUM(twf) AS twf_count,
    SUM(hdf) AS hdf_count,
    SUM(pwf) AS pwf_count,
    SUM(osf) AS osf_count,
    SUM(rnf) AS rnf_count,
    ROUND(AVG(temp_diff_k), 2) AS avg_temp_diff_k,
    ROUND(AVG(rotational_speed_rpm), 1) AS avg_rpm,
    ROUND(AVG(torque_nm), 2) AS avg_torque_nm,
    ROUND(AVG(power_w), 1) AS avg_power_w,
    ROUND(AVG(tool_wear_min), 1) AS avg_tool_wear_min
FROM machine_sensor_data
GROUP BY product_type, wear_stage;

-- ----------------------------------------------------------------------------
-- VIEW 4: Maintenance Expenditure by Machine, Month & Type (SIMULATED)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_maintenance_expenditure AS
SELECT
    mt.machine_id,
    m.machine_name,
    m.production_line,
    m.criticality,
    DATE_FORMAT(mt.maintenance_date, '%Y-%m') AS year_month_str,
    mt.maintenance_type,
    COUNT(*) AS work_order_count,
    ROUND(SUM(mt.labor_cost_usd), 2) AS labor_cost_usd,
    ROUND(SUM(mt.parts_cost_usd), 2) AS parts_cost_usd,
    ROUND(SUM(mt.total_cost_usd), 2) AS total_cost_usd
FROM maintenance_records mt
INNER JOIN machines m ON mt.machine_id = m.machine_id
GROUP BY
    mt.machine_id,
    m.machine_name,
    m.production_line,
    m.criticality,
    DATE_FORMAT(mt.maintenance_date, '%Y-%m'),
    mt.maintenance_type;

-- ----------------------------------------------------------------------------
-- VIEW 5: Downtime Analysis by Machine, Category & Reason (SIMULATED)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_downtime_analysis AS
SELECT
    d.machine_id,
    m.machine_name,
    m.production_line,
    m.criticality,
    d.downtime_category,
    d.failure_reason,
    COUNT(*) AS event_count,
    ROUND(SUM(d.downtime_hours), 2) AS total_downtime_hours,
    ROUND(AVG(d.downtime_hours), 2) AS avg_event_hours,
    ROUND(AVG(d.repair_hours), 2) AS avg_repair_hours,
    ROUND(SUM(d.estimated_cost_usd), 2) AS total_estimated_cost_usd
FROM downtime_records d
INNER JOIN machines m ON d.machine_id = m.machine_id
GROUP BY
    d.machine_id,
    m.machine_name,
    m.production_line,
    m.criticality,
    d.downtime_category,
    d.failure_reason;

-- ----------------------------------------------------------------------------
-- VIEW 6: Quality Performance by Line, Machine & Month (SIMULATED)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_quality_performance AS
SELECT
    q.production_line,
    q.machine_id,
    m.machine_name,
    DATE_FORMAT(q.inspection_date, '%Y-%m') AS year_month_str,
    COUNT(*) AS inspection_batches,
    SUM(q.units_inspected) AS total_units_inspected,
    SUM(q.defect_units) AS total_defect_units,
    ROUND(SUM(q.defect_units) / NULLIF(SUM(q.units_inspected), 0) * 100, 2) AS defect_rate_pct
FROM quality_inspections q
INNER JOIN machines m ON q.machine_id = m.machine_id
GROUP BY
    q.production_line,
    q.machine_id,
    m.machine_name,
    DATE_FORMAT(q.inspection_date, '%Y-%m');
