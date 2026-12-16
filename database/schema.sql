-- ============================================================================
-- FactoryIQ — MySQL Relational Database Schema
-- Database: factoryiq
--
-- Data Separation Policy:
--   1. `machine_sensor_data` holds the cleaned UCI AI4I 2020 benchmark dataset
--      (synthetic benchmark data, 10,000 rows).
--   2. `machines`, `production_records`, `downtime_records`,
--      `maintenance_records`, and `quality_inspections` hold clearly labelled
--      SIMULATED operational tables for relational analytics & BI dashboards.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS factoryiq
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE factoryiq;

-- ----------------------------------------------------------------------------
-- 1. Machine Sensor Data (AI4I 2020 Benchmark Dataset)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS machine_sensor_data (
    udi INT PRIMARY KEY,
    product_id VARCHAR(20) NOT NULL UNIQUE,
    product_type CHAR(1) NOT NULL,
    air_temp_k DECIMAL(6, 2) NOT NULL,
    process_temp_k DECIMAL(6, 2) NOT NULL,
    rotational_speed_rpm INT NOT NULL,
    torque_nm DECIMAL(6, 2) NOT NULL,
    tool_wear_min INT NOT NULL,
    machine_failure TINYINT NOT NULL,
    twf TINYINT NOT NULL,
    hdf TINYINT NOT NULL,
    pwf TINYINT NOT NULL,
    osf TINYINT NOT NULL,
    rnf TINYINT NOT NULL,
    temp_diff_k DECIMAL(6, 4) NOT NULL,
    air_temp_c DECIMAL(6, 2) NOT NULL,
    process_temp_c DECIMAL(6, 2) NOT NULL,
    power_w DECIMAL(10, 2) NOT NULL,
    overstrain_index DECIMAL(10, 2) NOT NULL,
    wear_stage VARCHAR(25) NOT NULL,
    INDEX idx_sensor_product_type (product_type),
    INDEX idx_sensor_failure (machine_failure),
    INDEX idx_sensor_wear_stage (wear_stage)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. Machines Master Table (SIMULATED)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS machines (
    machine_id VARCHAR(16) PRIMARY KEY,
    machine_name VARCHAR(64) NOT NULL,
    production_line VARCHAR(24) NOT NULL,
    machine_type VARCHAR(40) NOT NULL,
    install_year INT NOT NULL,
    criticality VARCHAR(16) NOT NULL,
    hourly_downtime_cost_usd DECIMAL(10, 2) NOT NULL,
    inspection_cost_usd DECIMAL(10, 2) NOT NULL,
    data_source VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
    INDEX idx_machines_line (production_line),
    INDEX idx_machines_criticality (criticality)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. Production Records (SIMULATED — 1 row per machine per workday)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS production_records (
    production_id VARCHAR(20) PRIMARY KEY,
    production_date DATE NOT NULL,
    machine_id VARCHAR(16) NOT NULL,
    production_line VARCHAR(24) NOT NULL,
    shift VARCHAR(32) NOT NULL,
    scheduled_hours DECIMAL(6, 2) NOT NULL,
    actual_run_hours DECIMAL(6, 2) NOT NULL,
    planned_units INT NOT NULL,
    actual_units INT NOT NULL,
    data_source VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
    CONSTRAINT fk_prod_machine
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_prod_date (production_date),
    INDEX idx_prod_machine_date (machine_id, production_date)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. Downtime Records (SIMULATED — Event-level log supporting MTBF & MTTR)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS downtime_records (
    downtime_id VARCHAR(20) PRIMARY KEY,
    machine_id VARCHAR(16) NOT NULL,
    start_timestamp DATETIME NOT NULL,
    end_timestamp DATETIME NOT NULL,
    downtime_hours DECIMAL(6, 2) NOT NULL,
    downtime_category VARCHAR(32) NOT NULL,
    failure_reason VARCHAR(64) NOT NULL,
    repair_hours DECIMAL(6, 2) NULL,
    estimated_cost_usd DECIMAL(12, 2) NOT NULL,
    data_source VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
    CONSTRAINT fk_downtime_machine
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_downtime_machine (machine_id),
    INDEX idx_downtime_category (downtime_category),
    INDEX idx_downtime_start (start_timestamp)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. Maintenance Records (SIMULATED — Preventive & Corrective work orders)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS maintenance_records (
    maintenance_id VARCHAR(20) PRIMARY KEY,
    machine_id VARCHAR(16) NOT NULL,
    maintenance_date DATE NOT NULL,
    maintenance_type VARCHAR(24) NOT NULL,
    downtime_id VARCHAR(20) NULL,
    labor_cost_usd DECIMAL(10, 2) NOT NULL,
    parts_cost_usd DECIMAL(10, 2) NOT NULL,
    total_cost_usd DECIMAL(10, 2) NOT NULL,
    technician_team VARCHAR(32) NOT NULL,
    data_source VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
    CONSTRAINT fk_maint_machine
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_maint_downtime
        FOREIGN KEY (downtime_id) REFERENCES downtime_records (downtime_id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    INDEX idx_maint_machine (machine_id),
    INDEX idx_maint_date (maintenance_date),
    INDEX idx_maint_type (maintenance_type)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. Quality Inspections (SIMULATED — Batch QC inspections)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS quality_inspections (
    inspection_id VARCHAR(20) PRIMARY KEY,
    inspection_date DATE NOT NULL,
    machine_id VARCHAR(16) NOT NULL,
    production_line VARCHAR(24) NOT NULL,
    product_type CHAR(1) NOT NULL,
    units_inspected INT NOT NULL,
    defect_units INT NOT NULL,
    primary_defect_type VARCHAR(40) NOT NULL,
    data_source VARCHAR(20) NOT NULL DEFAULT 'SIMULATED',
    CONSTRAINT fk_qc_machine
        FOREIGN KEY (machine_id) REFERENCES machines (machine_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_qc_machine (machine_id),
    INDEX idx_qc_date (inspection_date),
    INDEX idx_qc_line (production_line)
) ENGINE=InnoDB;
