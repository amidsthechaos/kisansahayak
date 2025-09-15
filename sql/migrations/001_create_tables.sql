-- sql/migrations/001_create_tables.sql
-- Supabase/Postgres schema for KisanSahayak
-- Run with psql or Supabase SQL editor.

-- Enable uuid extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE IF NOT EXISTS users (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  email text UNIQUE,
  phone text,
  display_name text,
  language text DEFAULT 'hi-IN', -- default language preference; multilingual support
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- User profiles (soil, location, farm history)
CREATE TABLE IF NOT EXISTS user_profiles (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id uuid REFERENCES users(id) ON DELETE CASCADE,
  state text,
  district text,
  taluka text,
  village text,
  lat double precision,
  lon double precision,
  soil_ph numeric, -- e.g. 6.5
  last_soil_test_date date,
  crop_history jsonb DEFAULT '{}'::jsonb, -- [{year:2023,crop:"wheat",area:1.2}, ...]
  preferences jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Crops / crop metadata (catalog)
CREATE TABLE IF NOT EXISTS crops (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  name text NOT NULL,
  scientific_name text,
  ideal_ph_min numeric,
  ideal_ph_max numeric,
  ideal_temp_min numeric,
  ideal_temp_max numeric,
  season text,
  notes text,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Prices table (metadata and pointer to source)
CREATE TABLE IF NOT EXISTS mandi_prices (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  crop_id uuid REFERENCES crops(id) ON DELETE SET NULL,
  mandi_name text,
  state text,
  district text,
  price numeric, -- INR per quintal or unit (unify units in metadata)
  unit text,
  source_url text,
  source_retrieved_at timestamptz, -- when scraped
  fetched_at timestamptz DEFAULT now(),
  raw_payload jsonb, -- store scraped raw JSON for debugging
  created_at timestamptz DEFAULT now()
);

-- Knowledge documents metadata (ICAR PDFs, advisories)
CREATE TABLE IF NOT EXISTS documents (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  title text,
  source text, -- e.g., ICAR, State Agri Dept
  source_url text,
  retrieved_at timestamptz, -- when the document was fetched
  qdrant_collection text DEFAULT 'kisansahayak_docs',
  qdrant_point_id text, -- optional pointer for original doc if useful
  metadata jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz DEFAULT now()
);

-- Mapping between Qdrant chunk point_id and Postgres metadata record
CREATE TABLE IF NOT EXISTS qdrant_chunks (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  qdrant_id text NOT NULL, -- Qdrant point id (string)
  document_id uuid REFERENCES documents(id) ON DELETE CASCADE,
  chunk_order integer,
  text_excerpt text, -- short excerpt for quick previews
  language text,
  created_at timestamptz DEFAULT now()
);

-- Chat sessions
CREATE TABLE IF NOT EXISTS chats (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id uuid REFERENCES users(id) ON DELETE CASCADE,
  title text,
  context jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

-- Messages
CREATE TABLE IF NOT EXISTS chat_messages (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  chat_id uuid REFERENCES chats(id) ON DELETE CASCADE,
  user_id uuid REFERENCES users(id) ON DELETE SET NULL,
  role text CHECK (role IN ('user','assistant','system','tool')),
  content text,
  tokens integer,
  sources jsonb DEFAULT '[]'::jsonb, -- e.g. [{source_url, excerpt, retrieved_at}]
  created_at timestamptz DEFAULT now()
);

-- ingestion logs for scheduled scrapes
CREATE TABLE IF NOT EXISTS ingestion_logs (
  id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
  source text,
  status text,
  message text,
  started_at timestamptz DEFAULT now(),
  finished_at timestamptz
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_profiles_user ON user_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_prices_crop ON mandi_prices(crop_id);
CREATE INDEX IF NOT EXISTS idx_docs_source ON documents(source);

-- Admin/flags table for system settings
CREATE TABLE IF NOT EXISTS system_flags (
  key text PRIMARY KEY,
  value jsonb,
  updated_at timestamptz DEFAULT now()
);
