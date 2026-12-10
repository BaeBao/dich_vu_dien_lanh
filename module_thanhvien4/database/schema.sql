-- Standalone development schema for member 4.
-- Do not apply this schema to the shared project database without team review.

CREATE DATABASE IF NOT EXISTS member4_technical_service
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE member4_technical_service;

CREATE TABLE IF NOT EXISTS work_orders (
    id INT NOT NULL AUTO_INCREMENT,
    order_code VARCHAR(40) NOT NULL,
    technical_team_id INT NULL,
    customer_id INT NOT NULL,
    customer_name VARCHAR(150) NOT NULL,
    customer_phone VARCHAR(30) NULL,
    device_id INT NOT NULL,
    device_name VARCHAR(150) NOT NULL,
    device_brand VARCHAR(100) NULL,
    device_model VARCHAR(100) NULL,
    device_serial_number VARCHAR(100) NULL,
    service_type VARCHAR(50) NOT NULL,
    request_description TEXT NOT NULL,
    service_address VARCHAR(255) NOT NULL,
    appointment_at DATETIME(6) NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'ASSIGNED',
    equipment_condition TEXT NULL,
    fault_cause TEXT NULL,
    inspection_result TEXT NULL,
    repair_plan TEXT NULL,
    work_performed TEXT NULL,
    final_result TEXT NULL,
    issue_notes TEXT NULL,
    started_at DATETIME(6) NULL,
    completed_at DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_work_orders_order_code (order_code),
    KEY ix_work_orders_technical_team_id (technical_team_id),
    KEY ix_work_orders_customer_id (customer_id),
    KEY ix_work_orders_device_id (device_id),
    KEY ix_work_orders_service_type (service_type),
    KEY ix_work_orders_status (status),
    KEY ix_work_orders_status_appointment (status, appointment_at),
    KEY ix_work_orders_appointment_at (appointment_at),
    KEY ix_work_orders_device_serial_number (device_serial_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS work_order_technicians (
    id INT NOT NULL AUTO_INCREMENT,
    work_order_id INT NOT NULL,
    technician_id INT NOT NULL,
    assigned_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    CONSTRAINT uq_work_order_technician
        UNIQUE (work_order_id, technician_id),
    KEY ix_work_order_technicians_work_order_id (work_order_id),
    KEY ix_work_order_technicians_technician_id (technician_id),
    CONSTRAINT fk_work_order_technicians_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_orders (id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS work_logs (
    id INT NOT NULL AUTO_INCREMENT,
    work_order_id INT NOT NULL,
    technician_id INT NOT NULL,
    content TEXT NOT NULL,
    step_result TEXT NULL,
    image_before_url VARCHAR(500) NULL,
    image_after_url VARCHAR(500) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY ix_work_logs_work_order_id (work_order_id),
    KEY ix_work_logs_technician_id (technician_id),
    KEY ix_work_logs_created_at (created_at),
    CONSTRAINT fk_work_logs_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_orders (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS materials (
    id INT NOT NULL AUTO_INCREMENT,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(150) NOT NULL,
    unit VARCHAR(30) NOT NULL,
    stock_quantity DECIMAL(12, 3) NOT NULL DEFAULT 0.000,
    unit_price DECIMAL(12, 2) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_materials_code (code),
    KEY ix_materials_name (name),
    CONSTRAINT ck_material_stock_nonnegative CHECK (stock_quantity >= 0),
    CONSTRAINT ck_material_price_nonnegative
        CHECK (unit_price IS NULL OR unit_price >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS work_order_materials (
    id INT NOT NULL AUTO_INCREMENT,
    work_order_id INT NOT NULL,
    material_id INT NOT NULL,
    technician_id INT NOT NULL,
    quantity DECIMAL(12, 3) NOT NULL,
    unit_price_at_use DECIMAL(12, 2) NULL,
    used_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY ix_work_order_materials_work_order_id (work_order_id),
    KEY ix_work_order_materials_material_id (material_id),
    KEY ix_work_order_materials_technician_id (technician_id),
    CONSTRAINT ck_work_order_material_quantity_positive CHECK (quantity > 0),
    CONSTRAINT fk_work_order_materials_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_orders (id),
    CONSTRAINT fk_work_order_materials_material
        FOREIGN KEY (material_id) REFERENCES materials (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS service_history (
    id INT NOT NULL AUTO_INCREMENT,
    work_order_id INT NOT NULL,
    customer_id INT NOT NULL,
    device_id INT NOT NULL,
    service_type VARCHAR(50) NOT NULL,
    actor_id INT NOT NULL,
    technician_id INT NULL,
    event_type VARCHAR(40) NOT NULL,
    previous_status VARCHAR(30) NULL,
    new_status VARCHAR(30) NULL,
    summary TEXT NOT NULL,
    occurred_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    KEY ix_service_history_work_order_id (work_order_id),
    KEY ix_service_history_customer_id (customer_id),
    KEY ix_service_history_device_id (device_id),
    KEY ix_service_history_service_type (service_type),
    KEY ix_service_history_actor_id (actor_id),
    KEY ix_service_history_technician_id (technician_id),
    KEY ix_service_history_occurred_at (occurred_at),
    KEY ix_service_history_customer_time (customer_id, occurred_at),
    KEY ix_service_history_device_time (device_id, occurred_at),
    CONSTRAINT fk_service_history_work_order
        FOREIGN KEY (work_order_id) REFERENCES work_orders (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
