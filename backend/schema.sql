-- Urban Air Quality Assistant - MySQL Relational Schema
-- Engine: MySQL 8.0+ | Charset: utf8mb4

CREATE DATABASE IF NOT EXISTS urban_air_quality
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE urban_air_quality;

-- 1. Users table
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(180) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  city VARCHAR(120) NULL,
  latitude DECIMAL(10, 6) NULL,
  longitude DECIMAL(10, 6) NULL,
  preferred_transport VARCHAR(60) NOT NULL DEFAULT 'public_transit',
  occupation VARCHAR(120) NULL,
  lifestyle_preferences JSON NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_users_email (email),
  INDEX idx_users_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Family members table (non-medical demographic/preference groups)
CREATE TABLE IF NOT EXISTS family_members (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(100) NOT NULL,
  age_group ENUM('infant_toddler', 'child', 'teen', 'adult', 'older_adult') NOT NULL DEFAULT 'adult',
  activity_level ENUM('low', 'moderate', 'high', 'outdoor_worker') NOT NULL DEFAULT 'moderate',
  sensitivity_category ENUM('none', 'general_air_sensitivity', 'outdoor_exercise_caution', 'heat_cold_caution') NOT NULL DEFAULT 'none',
  notes VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_family_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_family_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. User preferences table
CREATE TABLE IF NOT EXISTS user_preferences (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  theme ENUM('light', 'dark') NOT NULL DEFAULT 'light',
  aqi_standard ENUM('us_aqi', 'european_aqi') NOT NULL DEFAULT 'us_aqi',
  temperature_unit ENUM('celsius', 'fahrenheit') NOT NULL DEFAULT 'celsius',
  alert_threshold_aqi INT NOT NULL DEFAULT 101,
  email_alerts TINYINT(1) NOT NULL DEFAULT 0,
  work_schedule VARCHAR(120) NULL DEFAULT '09:00 - 18:00',
  school_schedule VARCHAR(120) NULL DEFAULT '08:30 - 15:30',
  indoor_purifier_available TINYINT(1) NOT NULL DEFAULT 0,
  home_ventilation_type VARCHAR(80) NOT NULL DEFAULT 'natural_windows',
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_pref_user (user_id),
  CONSTRAINT fk_pref_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Saved locations table
CREATE TABLE IF NOT EXISTS saved_locations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  label VARCHAR(100) NOT NULL,
  city VARCHAR(120) NOT NULL,
  region VARCHAR(120) NULL,
  country VARCHAR(120) NULL,
  latitude DECIMAL(10, 6) NOT NULL,
  longitude DECIMAL(10, 6) NOT NULL,
  is_default TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_saved_loc_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_saved_loc_user (user_id, is_default)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Recommendation history table
CREATE TABLE IF NOT EXISTS recommendation_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  module_type ENUM('daily_planner', 'indoor_advisor', 'sustainable_living') NOT NULL,
  location_name VARCHAR(160) NOT NULL,
  latitude DECIMAL(10, 6) NOT NULL,
  longitude DECIMAL(10, 6) NOT NULL,
  environmental_snapshot JSON NULL,
  recommendations_payload JSON NOT NULL,
  source_model VARCHAR(80) NOT NULL DEFAULT 'gemini-3.8-flash',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_rec_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_rec_user_module (user_id, module_type, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Chat history table
CREATE TABLE IF NOT EXISTS chat_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  session_id VARCHAR(64) NOT NULL,
  role ENUM('user', 'assistant') NOT NULL,
  message TEXT NOT NULL,
  context_snapshot JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_chat_user_session (user_id, session_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Daily activities table
CREATE TABLE IF NOT EXISTS daily_activities (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  family_member_id INT NULL,
  activity_date DATE NOT NULL,
  category ENUM('public_transport', 'carpool', 'active_travel', 'energy_saving', 'indoor_air', 'other') NOT NULL,
  title VARCHAR(180) NOT NULL,
  transport_mode VARCHAR(60) NULL,
  replaced_mode VARCHAR(60) NULL,
  distance_km DECIMAL(8, 2) NOT NULL DEFAULT 0.00,
  estimated_co2_saved_kg DECIMAL(10, 4) NOT NULL DEFAULT 0.0000,
  notes VARCHAR(255) NULL,
  completed TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_activity_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_activity_family FOREIGN KEY (family_member_id) REFERENCES family_members(id) ON DELETE SET NULL,
  INDEX idx_activity_user_date (user_id, activity_date),
  INDEX idx_activity_category (user_id, category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Impact records table (aggregated summaries + badges)
CREATE TABLE IF NOT EXISTS impact_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  period_type ENUM('weekly', 'monthly', 'all_time') NOT NULL,
  period_start DATE NOT NULL,
  actions_completed INT NOT NULL DEFAULT 0,
  public_transport_trips INT NOT NULL DEFAULT 0,
  carpool_trips INT NOT NULL DEFAULT 0,
  active_travel_trips INT NOT NULL DEFAULT 0,
  energy_saving_actions INT NOT NULL DEFAULT 0,
  total_co2_saved_kg DECIMAL(12, 4) NOT NULL DEFAULT 0.0000,
  badges_earned JSON NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_impact_user_period (user_id, period_type, period_start),
  CONSTRAINT fk_impact_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Pollution alerts table
CREATE TABLE IF NOT EXISTS pollution_alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  location_name VARCHAR(160) NOT NULL,
  latitude DECIMAL(10, 6) NOT NULL,
  longitude DECIMAL(10, 6) NOT NULL,
  aqi_value INT NOT NULL,
  aqi_standard ENUM('us_aqi', 'european_aqi') NOT NULL DEFAULT 'us_aqi',
  severity_level VARCHAR(50) NOT NULL,
  advisory_message TEXT NOT NULL,
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  triggered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_alert_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_alert_user_read (user_id, is_read, triggered_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
