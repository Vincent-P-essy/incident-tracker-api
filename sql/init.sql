-- Initial SQL schema (managed by Flask-Migrate in production)
-- This file is kept for reference only.

CREATE TYPE role_enum AS ENUM ('admin', 'analyst', 'viewer');
CREATE TYPE severity_enum AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE status_enum AS ENUM ('open', 'in_progress', 'resolved', 'closed');
