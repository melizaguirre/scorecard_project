CREATE DATABASE IF NOT EXISTS scorecard_db;
USE scorecard_db;

CREATE TABLE IF NOT EXISTS sectores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE
);

INSERT IGNORE INTO sectores (nombre) VALUES
('Banca y seguro'),
('Legal y cumplimiento'),
('Salud y farmacia'),
('Energía e industria'),
('Inmobiliario y construcción'),
('Agropecuario y alimenticio'),
('Comercio y venta'),
('Empresarial corporativo');

CREATE TABLE IF NOT EXISTS empresas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rtn VARCHAR(50) NOT NULL UNIQUE,
    nombre VARCHAR(255) NOT NULL,
    sector_id INT,
    FOREIGN KEY (sector_id) REFERENCES sectores(id)
);

CREATE TABLE IF NOT EXISTS contratos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ocid VARCHAR(255),
    contrato_id VARCHAR(255),
    rtn_empresa VARCHAR(50),
    nombre_empresa VARCHAR(255),
    comprador VARCHAR(255),
    titulo TEXT,
    monto DECIMAL(18,2),
    moneda VARCHAR(20),
    fecha_firma VARCHAR(100),
    descripcion TEXT
);