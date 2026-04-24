-- =============================================
-- CLOCKWISE — SEED DATA
-- Populates the database with test data.
-- Run AFTER schema.sql.
-- Usage: mysql -u root -p clockwise < seed.sql
-- =============================================

USE clockwise;

-- ── Services ──────────────────────────────────
INSERT INTO Service (name, price, duration, isActive) VALUES
    ('Haircut',            30.00, 30,  1),
    ('Hair Coloring',      85.00, 90,  1),
    ('Blowout',            45.00, 45,  1),
    ('Deep Conditioning',  55.00, 60,  1),
    ('Trim & Style',       40.00, 45,  1);

-- ── Business Hours (Monday–Friday 9am–5pm) ────
INSERT INTO Availability (date, startTime, endTime, isBlocked, reason) VALUES
    ('Monday',    '09:00:00', '17:00:00', 0, ''),
    ('Tuesday',   '09:00:00', '17:00:00', 0, ''),
    ('Wednesday', '09:00:00', '17:00:00', 0, ''),
    ('Thursday',  '09:00:00', '17:00:00', 0, ''),
    ('Friday',    '09:00:00', '17:00:00', 0, ''),
    ('Saturday',  '10:00:00', '14:00:00', 0, '');

-- ── Administrator account ─────────────────────
-- Password: Admin1234!
-- Hash generated with werkzeug generate_password_hash()
INSERT INTO User (passwordHash, email, role) VALUES
    ('scrypt:32768:8:1$placeholder$hashedvalue',
     'admin@clockwise.com', 'administrator');

SET @admin_uid = LAST_INSERT_ID();

INSERT INTO BusinessUser (employeeID, department) VALUES
    (@admin_uid, 'Management');

INSERT INTO Administrator (adminID, adminLevel) VALUES
    (@admin_uid, 1);

-- ── Staff account ─────────────────────────────
-- Password: Staff1234!
INSERT INTO User (passwordHash, email, role) VALUES
    ('scrypt:32768:8:1$placeholder$hashedvalue',
     'staff@clockwise.com', 'staff');

SET @staff_uid = LAST_INSERT_ID();

INSERT INTO BusinessUser (employeeID, department) VALUES
    (@staff_uid, 'Stylists');

-- ── Client account ────────────────────────────
-- Password: Client1234!
INSERT INTO User (passwordHash, email, role) VALUES
    ('scrypt:32768:8:1$placeholder$hashedvalue',
     'client@clockwise.com', 'client');

SET @client_uid = LAST_INSERT_ID();

INSERT INTO Client (clientID, phone, commPref, notes) VALUES
    (@client_uid, '555-123-4567', 'email', '');

-- ── Sample appointments ───────────────────────
INSERT INTO Appointment (clientID, serviceID, staffID, startTime, endTime, status) VALUES
    (@client_uid, 1, @staff_uid,
     DATE_FORMAT(NOW() + INTERVAL 2 DAY, '%Y-%m-%d 10:00:00'),
     DATE_FORMAT(NOW() + INTERVAL 2 DAY, '%Y-%m-%d 10:30:00'),
     'confirmed'),
    (@client_uid, 2, @staff_uid,
     DATE_FORMAT(NOW() + INTERVAL 7 DAY, '%Y-%m-%d 14:00:00'),
     DATE_FORMAT(NOW() + INTERVAL 7 DAY, '%Y-%m-%d 15:30:00'),
     'confirmed'),
    (@client_uid, 3, @staff_uid,
     DATE_FORMAT(NOW() - INTERVAL 7 DAY, '%Y-%m-%d 11:00:00'),
     DATE_FORMAT(NOW() - INTERVAL 7 DAY, '%Y-%m-%d 11:45:00'),
     'completed');
