-- Milestone 3 report, section 2.3: the tables of the database and their columns, keys, constraints,
-- indexes and trigger, as PostgreSQL describes them. Read-only.
--   psql "$DATABASE_URL" -X -a -f docs/milestone3/evidence/2.3-structure.sql
SELECT version();
-- The 13 tables
\dt
-- Accounts (Harun Yahya Tamar)
\d users
\d user_profiles
-- Catalog and collections (Osman Nurullah Okutan)
\d games
\d categories
\d game_categories
\d collection_items
-- Venues and events (Muhammet Böler)
\d venues
\d events
-- Registrations and event games (Ahmet Arif Akçay)
\d event_registrations
\d event_games
-- Plays and reviews (Efe Bekteş)
\d play_sessions
\d play_results
\d game_reviews
-- The trigger function of events and the extension of the catalog search
\df check_event_capacity
\dx pg_trgm
