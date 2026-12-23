CREATE DATABASE IF NOT EXISTS smart_house_db
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;
USE smart_house_db;

CREATE TABLE IF NOT EXISTS roles(
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS users(
	id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS homes(
	id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS home_members(
	user_id INT NOT NULL,
    home_id INT NOT NULL,
    role_id INT NOT NULL,
    PRIMARY KEY (user_id, home_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (home_id) REFERENCES homes(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS rooms(
	id INT AUTO_INCREMENT PRIMARY KEY,
    home_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    FOREIGN KEY (home_id) REFERENCES homes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS device_types(
	id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS devices(
	id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    type_id INT NOT NULL,
    min_role_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    is_online BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
    FOREIGN KEY (type_id) REFERENCES device_types(id) ON DELETE RESTRICT,
    FOREIGN KEY (min_role_id) REFERENCES roles(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS device_parameters(
	id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    param_name VARCHAR(100) NOT NULL,
    param_value VARCHAR(100) NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
    INDEX idx_param_name (param_name)
);

CREATE TABLE IF NOT EXISTS scenarios(
	id INT AUTO_INCREMENT PRIMARY KEY,
    home_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    trigger_device_id INT NOT NULL,
    condition_expr VARCHAR(100) NOT NULL,
    target_device_id INT NOT NULL,
    action_cmd VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (home_id) REFERENCES homes(id) ON DELETE CASCADE,
    FOREIGN KEY (trigger_device_id) REFERENCES devices(id) ON DELETE CASCADE,
    FOREIGN KEY (target_device_id) REFERENCES devices(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS events(
	id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_value VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,
    INDEX idx_events_created (created_at)
);







