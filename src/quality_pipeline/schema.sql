CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS raw.sensor_readings (
    unit_id               integer PRIMARY KEY,
    batch_date            date NOT NULL,
    air_temperature_k     numeric(6, 1) NOT NULL,
    process_temperature_k numeric(6, 1) NOT NULL,
    rotational_speed_rpm  integer NOT NULL,
    torque_nm             numeric(6, 1) NOT NULL,
    tool_wear_min         integer NOT NULL,
    loaded_at             timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.production_records (
    unit_id         integer PRIMARY KEY,
    batch_date      date NOT NULL,
    product_id      text NOT NULL,
    product_grade   text NOT NULL,
    machine_failure smallint NOT NULL,
    twf             smallint NOT NULL,
    hdf             smallint NOT NULL,
    pwf             smallint NOT NULL,
    osf             smallint NOT NULL,
    rnf             smallint NOT NULL,
    loaded_at       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS sensor_readings_batch_date ON raw.sensor_readings (batch_date);
CREATE INDEX IF NOT EXISTS production_records_batch_date ON raw.production_records (batch_date);

CREATE TABLE IF NOT EXISTS ops.quarantine (
    quarantine_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    batch_date     date NOT NULL,
    feed           text NOT NULL,
    unit_id        text NOT NULL,
    reasons        text[] NOT NULL,
    row_data       jsonb NOT NULL,
    quarantined_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.batch_log (
    batch_date     date PRIMARY KEY,
    status         text NOT NULL CHECK (status IN ('loaded', 'rejected')),
    units_seen     integer NOT NULL,
    units_loaded   integer NOT NULL,
    rows_rejected  integer NOT NULL,
    finished_at    timestamptz NOT NULL DEFAULT now()
);
