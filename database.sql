-- Taxi Booking System database schema (MySQL 8+)
-- Run this complete file once in MySQL Workbench.
CREATE DATABASE IF NOT EXISTS taxi_booking_system
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE taxi_booking_system;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    address VARCHAR(255) NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS drivers (
    driver_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    licence_number VARCHAR(60) NOT NULL UNIQUE,
    photo_path VARCHAR(500) NULL,
    vehicle_name VARCHAR(100) NOT NULL,
    vehicle_number VARCHAR(30) NOT NULL UNIQUE,
    vehicle_type ENUM('2 Wheeler','4 Wheeler') NOT NULL,
    availability ENUM('available','busy','unavailable') NOT NULL DEFAULT 'available',
    CONSTRAINT fk_drivers_user FOREIGN KEY (user_id) REFERENCES users(user_id)
      ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS routes (
    route_id INT AUTO_INCREMENT PRIMARY KEY,
    from_location_id INT NOT NULL,
    to_location_id INT NOT NULL,
    distance_km DECIMAL(6,2) NOT NULL,
    CONSTRAINT uq_route_pair UNIQUE (from_location_id, to_location_id),
    CONSTRAINT ck_route_positive CHECK (distance_km > 0),
    CONSTRAINT fk_route_from FOREIGN KEY (from_location_id) REFERENCES locations(location_id),
    CONSTRAINT fk_route_to FOREIGN KEY (to_location_id) REFERENCES locations(location_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    driver_id INT NULL,
    pickup_location_id INT NOT NULL,
    destination_location_id INT NOT NULL,
    vehicle_type ENUM('2 Wheeler','4 Wheeler') NOT NULL,
    ride_schedule ENUM('Immediate','Scheduled') NOT NULL DEFAULT 'Immediate',
    ride_time DATETIME NULL,
    distance_km DECIMAL(6,2) NOT NULL,
    fare DECIMAL(10,2) NOT NULL,
    status ENUM('quoted','searching','pending','accepted','driver_arriving','in_progress','completed','rejected','cancelled','no_driver') NOT NULL DEFAULT 'quoted',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT ck_booking_route CHECK (pickup_location_id <> destination_location_id),
    CONSTRAINT fk_booking_customer FOREIGN KEY (customer_id) REFERENCES users(user_id),
    CONSTRAINT fk_booking_driver FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE SET NULL,
    CONSTRAINT fk_booking_pickup FOREIGN KEY (pickup_location_id) REFERENCES locations(location_id),
    CONSTRAINT fk_booking_destination FOREIGN KEY (destination_location_id) REFERENCES locations(location_id),
    INDEX idx_booking_customer_date (customer_id, created_at),
    INDEX idx_booking_driver_status (driver_id, status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS booking_offers (
    offer_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    driver_id INT NOT NULL,
    status ENUM('offered','accepted','rejected','expired') NOT NULL DEFAULT 'offered',
    offered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    responded_at DATETIME NULL,
    CONSTRAINT uq_offer_booking_driver UNIQUE (booking_id, driver_id),
    CONSTRAINT fk_offer_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
    CONSTRAINT fk_offer_driver FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ratings (
    rating_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    customer_id INT NOT NULL,
    driver_id INT NULL,
    stars TINYINT NOT NULL,
    comment VARCHAR(500) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_rating_stars CHECK (stars BETWEEN 1 AND 5),
    CONSTRAINT fk_rating_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
    CONSTRAINT fk_rating_customer FOREIGN KEY (customer_id) REFERENCES users(user_id),
    CONSTRAINT fk_rating_driver FOREIGN KEY (driver_id) REFERENCES drivers(driver_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    amount DECIMAL(10,2) NOT NULL,
    method ENUM('cash','online_demo') NOT NULL,
    status ENUM('paid','pending') NOT NULL DEFAULT 'paid',
    receipt_number VARCHAR(40) NOT NULL UNIQUE,
    paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payment_booking FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
) ENGINE=InnoDB;

INSERT IGNORE INTO locations (name) VALUES
 ('Bhaisepati'), ('Khokhana'), ('Nakkhu'), ('Pulchowk'), ('Thapathali'), ('Baneshwor');

-- Distances provided for this project. Each row is an undirected map edge;
-- the application reads the rows in both directions when finding a route.
INSERT IGNORE INTO routes (from_location_id, to_location_id, distance_km)
SELECT a.location_id, b.location_id, x.distance_km
FROM (SELECT 'Bhaisepati' a, 'Khokhana' b, 5.0 distance_km UNION ALL
      SELECT 'Bhaisepati','Nakkhu',1.0 UNION ALL
      SELECT 'Nakkhu','Khokhana',6.0 UNION ALL
      SELECT 'Nakkhu','Pulchowk',3.0 UNION ALL
      SELECT 'Bhaisepati','Pulchowk',4.0 UNION ALL
      SELECT 'Khokhana','Pulchowk',9.0 UNION ALL
      SELECT 'Thapathali','Pulchowk',3.0 UNION ALL
      SELECT 'Nakkhu','Thapathali',6.0 UNION ALL
      SELECT 'Bhaisepati','Thapathali',7.0 UNION ALL
      SELECT 'Khokhana','Thapathali',12.0 UNION ALL
      SELECT 'Baneshwor','Thapathali',5.0 UNION ALL
      SELECT 'Pulchowk','Baneshwor',8.0 UNION ALL
      SELECT 'Nakkhu','Baneshwor',11.0 UNION ALL
      SELECT 'Bhaisepati','Baneshwor',12.0 UNION ALL
      SELECT 'Khokhana','Baneshwor',17.0) x
JOIN locations a ON a.name=x.a
JOIN locations b ON b.name=x.b;

-- Demo administrator (not registered through the application):
-- Email: admin@taxi.local | Password: Admin@12345
INSERT IGNORE INTO admins (full_name, email, password_hash) VALUES
('System Administrator', 'admin@taxi.local', 'pbkdf2_sha256$260000$ec488f9b1e245008b4f416b6c8e9bcb4$19beb1347c6021a289e0ac244e6afd228893ac7e62f34bd59088b69bfbc52c0d');

CREATE TABLE IF NOT EXISTS customers (
    user_id INT PRIMARY KEY,
    CONSTRAINT fk_customers_user FOREIGN KEY (user_id) REFERENCES users(user_id)
      ON DELETE CASCADE
) ENGINE=InnoDB;
USE taxi_booking_system;
DESCRIBE bookings;
