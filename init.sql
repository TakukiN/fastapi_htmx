-- Database initialization script
-- This script runs when the PostgreSQL container is first created

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pg_trgm for text similarity search
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Create schema if needed (optional)
-- CREATE SCHEMA IF NOT EXISTS app;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE media_sharing TO postgres;
