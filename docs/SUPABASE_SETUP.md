# Supabase PostgreSQL setup

The SQL file `backend/supabase_schema.sql` is intended for a new Supabase project. It creates five connected tables, indexes, validation triggers, and row-level security. It does not move existing SQLite data into Supabase. `CREATE TABLE IF NOT EXISTS` does not migrate a pre-existing incompatible table; use a fresh project or review schema differences first.

## 1. Create the tables

1. Open your Supabase project dashboard and select **SQL Editor**.
2. Open [supabase_schema.sql](../backend/supabase_schema.sql) from this project and copy the entire file.
3. Paste it into a new query and run it once. Confirm it succeeds.
4. In Table Editor, check for `documents`, `checks`, `claims`, `required_facts`, and `fact_checks`.

The script enables row-level security and revokes browser roles on these tables; it creates no public access policies. The Python backend connects directly using a database role. **This does not make SourceCheck private:** its HTTP endpoints currently have no login or per-user authorization, so anyone who can reach a publicly deployed app can list and delete checks. Do not expose real or sensitive documents until authentication and ownership checks are implemented.

## 2. Configure the backend connection

1. In Supabase, click **Connect**, select the shared pooler in **transaction mode**, and copy the PostgreSQL URI. Supabase recommends this mode for serverless applications. Use the exact host, username and port shown in the dashboard.
2. Replace the password placeholder with your database password. URL-encode reserved characters in the password.
3. In Vercel project settings, add a **server-side** environment variable named `DATABASE_URL` containing the URI. Never put this value in React code, Git, screenshots, or chat.
4. Add the variable for the deployment environments you intend to use, then redeploy after configuring the frontend/backend deployment.

The Python adapter uses TLS (`sslmode=require`), disables prepared statements for transaction pooling, and opens short-lived connections. It does not automatically run migrations at startup. The existing SQLite backend remains the local default when `DATABASE_URL` is unset. The Vercel path fails explicitly if `DATABASE_URL` is missing.

The current application does not yet have a verified Vercel deployment configuration; creating these tables alone does not publish the frontend and backend. Database connection credentials are different from a Supabase project URL or anon key.

## 3. Verify after deployment

Create a check using synthetic text. Confirm that history shows it, reopening returns the same evidence, and deleting the check removes its claims and fact-check rows. Test a restart or new deployment to confirm data persists. Do not run these checks against private data while the API has no authentication.

The optional live PostgreSQL integration test uses `SOURCECHECK_TEST_DATABASE_URL`; run it only against a disposable database that already has the schema. It inserts a document and required fact that remain after the test; the test deletes only its check.

Supabase connection reference: https://supabase.com/docs/guides/database/connecting-to-postgres
