-- Read-only role for the Text-to-SQL bot. Run as the database owner.
-- The password comes from psql:  -v pw=YOUR_PASSWORD  (it is never stored in this file).
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sql_reader') THEN
    CREATE ROLE sql_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
  END IF;
END
$$;
ALTER ROLE sql_reader WITH PASSWORD :'pw';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE vendors TO sql_reader;
GRANT USAGE ON SCHEMA public TO sql_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_reader;
ALTER ROLE sql_reader SET default_transaction_read_only = on;
ALTER ROLE sql_reader SET statement_timeout = '5s';
ALTER ROLE sql_reader SET search_path = public;