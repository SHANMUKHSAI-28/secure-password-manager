-- Users table (Managed by Django Auth)
-- This maps to the 'auth_user' table in the database
CREATE TABLE auth_user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,
    email VARCHAR(254) NOT NULL,
    first_name VARCHAR(150) NOT NULL,
    last_name VARCHAR(150) NOT NULL,
    is_superuser TINYINT(1) NOT NULL,
    is_staff TINYINT(1) NOT NULL,
    is_active TINYINT(1) NOT NULL,
    date_joined DATETIME(6) NOT NULL,
    last_login DATETIME(6)
);

-- User Profile (Roles and PIN)
CREATE TABLE vault_userprofile (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    role VARCHAR(10) NOT NULL,
    security_pin VARCHAR(128),
    user_id INT NOT NULL UNIQUE,
    CONSTRAINT fk_userprofile_user FOREIGN KEY (user_id) REFERENCES auth_user(id)
);

-- Credentials Vault
CREATE TABLE vault_credential (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    service_name VARCHAR(255) NOT NULL,
    username VARCHAR(255) NOT NULL,
    password VARCHAR(255) NOT NULL,
    url VARCHAR(200),
    notes LONGTEXT,
    category VARCHAR(100) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    user_id INT NOT NULL,
    CONSTRAINT fk_credential_user FOREIGN KEY (user_id) REFERENCES auth_user(id)
);

-- Audit Logs
CREATE TABLE vault_auditlog (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    action VARCHAR(10) NOT NULL,
    resource VARCHAR(255) NOT NULL,
    details LONGTEXT,
    ip_address CHAR(39),
    timestamp DATETIME(6) NOT NULL,
    user_id INT,
    CONSTRAINT fk_auditlog_user FOREIGN KEY (user_id) REFERENCES auth_user(id)
);