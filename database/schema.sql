-- =============================================
-- CLOCKWISE — DATABASE SCHEMA
-- Run this file once to create all tables.
-- Usage: mysql -u root -p < schema.sql
-- =============================================

CREATE DATABASE IF NOT EXISTS clockwise
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE clockwise;

-- ── User (base table) ─────────────────────────
CREATE TABLE IF NOT EXISTS User (
    userID       INT          NOT NULL AUTO_INCREMENT,
    passwordHash VARCHAR(255) NOT NULL,
    email        VARCHAR(100) NOT NULL UNIQUE,
    role         VARCHAR(20)  NOT NULL,
    PRIMARY KEY (userID)
);

-- ── Client (inherits from User) ───────────────
CREATE TABLE IF NOT EXISTS Client (
    clientID INT          NOT NULL,
    phone    VARCHAR(20),
    commPref VARCHAR(50)  DEFAULT 'email',
    notes    TEXT,
    PRIMARY KEY (clientID),
    CONSTRAINT fk_client_user
        FOREIGN KEY (clientID) REFERENCES User(userID)
        ON DELETE CASCADE
);

-- ── BusinessUser (inherits from User) ─────────
CREATE TABLE IF NOT EXISTS BusinessUser (
    employeeID INT          NOT NULL,
    department VARCHAR(100),
    PRIMARY KEY (employeeID),
    CONSTRAINT fk_businessuser_user
        FOREIGN KEY (employeeID) REFERENCES User(userID)
        ON DELETE CASCADE
);

-- ── Administrator (inherits from BusinessUser) ─
CREATE TABLE IF NOT EXISTS Administrator (
    adminID    INT NOT NULL,
    adminLevel INT NOT NULL DEFAULT 1,
    PRIMARY KEY (adminID),
    CONSTRAINT fk_admin_businessuser
        FOREIGN KEY (adminID) REFERENCES BusinessUser(employeeID)
        ON DELETE CASCADE
);

-- ── Service ───────────────────────────────────
CREATE TABLE IF NOT EXISTS Service (
    serviceID INT           NOT NULL AUTO_INCREMENT,
    name      VARCHAR(100)  NOT NULL,
    price     DOUBLE        NOT NULL,
    duration  INT           NOT NULL,
    isActive  TINYINT(1)    NOT NULL DEFAULT 1,
    PRIMARY KEY (serviceID)
);

-- ── Availability ──────────────────────────────
CREATE TABLE IF NOT EXISTS Availability (
    availID   INT          NOT NULL AUTO_INCREMENT,
    date      VARCHAR(20)  NOT NULL,
    startTime TIME         NOT NULL,
    endTime   TIME         NOT NULL,
    isBlocked TINYINT(1)   NOT NULL DEFAULT 0,
    reason    VARCHAR(255) DEFAULT '',
    PRIMARY KEY (availID)
);

-- ── Appointment ───────────────────────────────
CREATE TABLE IF NOT EXISTS Appointment (
    apptID    INT         NOT NULL AUTO_INCREMENT,
    clientID  INT         NOT NULL,
    serviceID INT         NOT NULL,
    staffID   INT         NOT NULL,
    startTime DATETIME    NOT NULL,
    endTime   DATETIME    NOT NULL,
    status    VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    PRIMARY KEY (apptID),
    CONSTRAINT fk_appt_client
        FOREIGN KEY (clientID)  REFERENCES Client(clientID),
    CONSTRAINT fk_appt_service
        FOREIGN KEY (serviceID) REFERENCES Service(serviceID),
    CONSTRAINT fk_appt_staff
        FOREIGN KEY (staffID)   REFERENCES BusinessUser(employeeID)
);

-- ── CustomerPreference ────────────────────────
CREATE TABLE IF NOT EXISTS CustomerPreference (
    prefID      INT         NOT NULL AUTO_INCREMENT,
    clientID    INT         NOT NULL,
    prefService INT,
    prefTime    TIME,
    commChannel VARCHAR(50) NOT NULL DEFAULT 'email',
    PRIMARY KEY (prefID),
    CONSTRAINT fk_pref_client
        FOREIGN KEY (clientID)    REFERENCES Client(clientID),
    CONSTRAINT fk_pref_service
        FOREIGN KEY (prefService) REFERENCES Service(serviceID)
);

-- ── Notification ──────────────────────────────
CREATE TABLE IF NOT EXISTS Notification (
    notifID   INT         NOT NULL AUTO_INCREMENT,
    apptID    INT         NOT NULL,
    clientID  INT         NOT NULL,
    notifType VARCHAR(50) NOT NULL,
    sentAt    DATETIME,
    channel   VARCHAR(50) NOT NULL,
    PRIMARY KEY (notifID),
    CONSTRAINT fk_notif_appt
        FOREIGN KEY (apptID)   REFERENCES Appointment(apptID),
    CONSTRAINT fk_notif_client
        FOREIGN KEY (clientID) REFERENCES Client(clientID)
);

-- ── AnalyticsReport ───────────────────────────
CREATE TABLE IF NOT EXISTS AnalyticsReport (
    reportID         INT    NOT NULL AUTO_INCREMENT,
    periodStart      DATE   NOT NULL,
    periodEnd        DATE   NOT NULL,
    totalRevenue     DOUBLE NOT NULL DEFAULT 0,
    totalBookings    INT    NOT NULL DEFAULT 0,
    cancellationRate DOUBLE NOT NULL DEFAULT 0,
    PRIMARY KEY (reportID)
);
