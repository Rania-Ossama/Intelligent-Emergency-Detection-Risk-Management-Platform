-- Run ONCE as the PostgreSQL admin (user "postgres"), e.g. in pgAdmin's Query Tool:
--   Servers > PostgreSQL > Databases > postgres  ->  Tools > Query Tool  ->  paste  ->  Run (F5)
-- Change the password, then put the same values in backend/.env

CREATE USER emergency_user WITH PASSWORD 'CHANGE_ME_TO_A_REAL_PASSWORD';

-- CREATEDB lets Django's test runner create a throw-away test database
ALTER USER emergency_user CREATEDB;

CREATE DATABASE emergency_db OWNER emergency_user ENCODING 'UTF8';
