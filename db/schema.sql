-- =====================================================================
-- TableTop Nights - BBF 302E Database Systems, Team ASLANLAR
-- PostgreSQL 16 schema. Implements Section 6 of the Milestone 2 report.
-- Run:  psql -d tabletop -f db/schema.sql   (drops and recreates all tables)
-- =====================================================================

DROP TABLE IF EXISTS game_reviews, play_results, play_sessions, event_games,
    event_registrations, events, venues, collection_items, game_categories,
    categories, games, user_profiles, users CASCADE;
DROP FUNCTION IF EXISTS check_event_capacity() CASCADE;
DROP FUNCTION IF EXISTS check_venue_capacity() CASCADE;
DROP FUNCTION IF EXISTS preserve_deleted_user_history() CASCADE;

SET timezone = 'Europe/Istanbul';

-- Trigram operators for the catalog search (ILIKE '%text%' cannot use a B-tree index).
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------------------------------------------------------------
-- Accounts (Harun Yahya Tamar)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    user_id        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username       VARCHAR(30)  NOT NULL UNIQUE CHECK (char_length(username) >= 3),
    email          VARCHAR(255) NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash  VARCHAR(255) NOT NULL,
    role           VARCHAR(10)  NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    last_login_at  TIMESTAMPTZ
);

CREATE TABLE user_profiles (
    user_id           INT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    display_name      VARCHAR(50)  NOT NULL,
    city              VARCHAR(50)  NOT NULL DEFAULT 'İstanbul',
    district          VARCHAR(50),
    bio               VARCHAR(500),
    experience_level  VARCHAR(12)  NOT NULL DEFAULT 'beginner'
                      CHECK (experience_level IN ('beginner', 'intermediate', 'experienced')),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Sentinel anonymous user (user_id = 0) used as the ON DELETE SET DEFAULT target so deleting a user
-- preserves event/venue ownership, registrations and play results (including winners) without NULLs.
INSERT INTO users (user_id, username, email, password_hash, role, is_active)
OVERRIDING SYSTEM VALUE
VALUES (0, 'deleted_user', 'deleted@tabletop.local', '!disabled', 'user', FALSE);

INSERT INTO user_profiles (user_id, display_name, city, experience_level)
VALUES (0, 'Deleted User', 'İstanbul', 'beginner');

-- ---------------------------------------------------------------------
-- Catalog and collections (Osman Nurullah Okutan)
-- ---------------------------------------------------------------------
CREATE TABLE games (
    game_id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name              VARCHAR(150) NOT NULL,
    publication_year  SMALLINT CHECK (publication_year BETWEEN 1800 AND 2100),
    min_players       SMALLINT NOT NULL CHECK (min_players >= 1),
    max_players       SMALLINT NOT NULL,
    min_playtime      SMALLINT NOT NULL CHECK (min_playtime > 0),
    max_playtime      SMALLINT NOT NULL,
    min_age           SMALLINT NOT NULL DEFAULT 0 CHECK (min_age BETWEEN 0 AND 21),
    description       TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT games_players_range  CHECK (max_players >= min_players),
    CONSTRAINT games_playtime_range CHECK (max_playtime >= min_playtime),
    -- NULLS NOT DISTINCT (PostgreSQL 15+): two games with the same name and no year are duplicates too.
    CONSTRAINT games_name_year_uq   UNIQUE NULLS NOT DISTINCT (name, publication_year)
);

CREATE TABLE categories (
    category_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         VARCHAR(50) NOT NULL UNIQUE,
    description  VARCHAR(255)
);

CREATE TABLE game_categories (
    game_id      INT NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,
    category_id  INT NOT NULL REFERENCES categories(category_id) ON DELETE CASCADE,
    PRIMARY KEY (game_id, category_id)
);

CREATE TABLE collection_items (
    item_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    game_id    INT NOT NULL REFERENCES games(game_id) ON DELETE RESTRICT,
    condition  VARCHAR(10) NOT NULL DEFAULT 'good' CHECK (condition IN ('new', 'good', 'worn')),
    note       VARCHAR(255),
    added_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT collection_items_user_game_uq UNIQUE (user_id, game_id)
);

-- ---------------------------------------------------------------------
-- Venues and events (Muhammet Böler)
-- ---------------------------------------------------------------------
CREATE TABLE venues (
    venue_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_by  INT NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT,
    name        VARCHAR(100) NOT NULL,
    venue_type  VARCHAR(10)  NOT NULL CHECK (venue_type IN ('home', 'cafe', 'club', 'other')),
    city        VARCHAR(50)  NOT NULL,
    district    VARCHAR(50)  NOT NULL,
    address     VARCHAR(255) NOT NULL,
    capacity    SMALLINT     NOT NULL CHECK (capacity BETWEEN 2 AND 100),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE events (
    event_id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    host_id           INT NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT,
    venue_id          INT NOT NULL REFERENCES venues(venue_id) ON DELETE RESTRICT,
    title             VARCHAR(100) NOT NULL,
    description       TEXT,
    start_time        TIMESTAMPTZ  NOT NULL,
    end_time          TIMESTAMPTZ  NOT NULL,
    max_players       SMALLINT     NOT NULL CHECK (max_players BETWEEN 2 AND 30),
    experience_level  VARCHAR(12)  NOT NULL DEFAULT 'any'
                      CHECK (experience_level IN ('any', 'beginner', 'intermediate', 'experienced')),
    status            VARCHAR(10)  NOT NULL DEFAULT 'scheduled'
                      CHECK (status IN ('scheduled', 'cancelled')),
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT events_time_order CHECK (end_time > start_time)
);

-- Cross-table rule: an event cannot have more players than its venue holds.
CREATE FUNCTION check_event_capacity() RETURNS trigger AS $$
DECLARE
    venue_capacity SMALLINT;
BEGIN
    SELECT capacity INTO venue_capacity FROM venues WHERE venue_id = NEW.venue_id;
    IF NEW.max_players > venue_capacity THEN
        RAISE EXCEPTION 'max_players (%) exceeds the capacity of venue % (%)',
            NEW.max_players, NEW.venue_id, venue_capacity
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER events_capacity_check
    BEFORE INSERT OR UPDATE OF max_players, venue_id ON events
    FOR EACH ROW EXECUTE FUNCTION check_event_capacity();

-- Cross-table rule (reverse direction): a venue's capacity cannot be lowered below the player limit
-- of any scheduled event hosted at that venue.
CREATE FUNCTION check_venue_capacity() RETURNS trigger AS $$
DECLARE
    max_needed SMALLINT;
BEGIN
    SELECT COALESCE(MAX(max_players), 0) INTO max_needed
    FROM events
    WHERE venue_id = NEW.venue_id AND status = 'scheduled';
    IF NEW.capacity < max_needed THEN
        RAISE EXCEPTION 'capacity (%) of venue % cannot be less than the largest scheduled event max_players (%)',
            NEW.capacity, NEW.venue_id, max_needed
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER venues_capacity_check
    BEFORE UPDATE OF capacity ON venues
    FOR EACH ROW EXECUTE FUNCTION check_venue_capacity();

-- ---------------------------------------------------------------------
-- Registrations and event games (Ahmet Arif Akçay)
-- ---------------------------------------------------------------------
CREATE TABLE event_registrations (
    event_id       INT NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
    user_id        INT NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT,
    status         VARCHAR(10) NOT NULL CHECK (status IN ('confirmed', 'waitlisted', 'cancelled')),
    attendance     VARCHAR(8)  CHECK (attendance IN ('attended', 'no_show')),
    registered_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, user_id),
    CONSTRAINT event_registrations_attendance_confirmed
        CHECK (attendance IS NULL OR status = 'confirmed')
);

CREATE TABLE event_games (
    event_id  INT NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
    item_id   INT NOT NULL REFERENCES collection_items(item_id) ON DELETE CASCADE,
    status    VARCHAR(10) NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending', 'approved', 'rejected')),
    added_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, item_id)
);

-- ---------------------------------------------------------------------
-- Plays, results and reviews (Efe Bekteş)
-- ---------------------------------------------------------------------
CREATE TABLE play_sessions (
    session_id        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id          INT NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
    game_id           INT NOT NULL REFERENCES games(game_id) ON DELETE RESTRICT,
    recorded_by       INT NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT,
    started_at        TIMESTAMPTZ,
    duration_minutes  SMALLINT CHECK (duration_minutes BETWEEN 1 AND 1440),
    notes             VARCHAR(255),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE play_results (
    session_id  INT NOT NULL REFERENCES play_sessions(session_id) ON DELETE CASCADE,
    user_id     INT NOT NULL DEFAULT 0 REFERENCES users(user_id) ON DELETE SET DEFAULT,
    score       INT,
    is_winner   BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (session_id, user_id)
);

-- Prevent deleting the sentinel anonymous user (user_id = 0), and avoid composite PK collisions
-- on (event_id, user_id) / (session_id, user_id) if two deleted users shared an event or play session.
CREATE FUNCTION preserve_deleted_user_history() RETURNS trigger AS $$
BEGIN
    IF OLD.user_id = 0 THEN
        RAISE EXCEPTION 'The anonymous deleted_user sentinel (user_id = 0) cannot be deleted'
            USING ERRCODE = 'restrict_violation';
    END IF;

    -- If another deleted user already occupies (event_id, 0), drop the duplicate before SET DEFAULT runs.
    DELETE FROM event_registrations r
    WHERE r.user_id = OLD.user_id
      AND EXISTS (SELECT 1 FROM event_registrations e0
                  WHERE e0.event_id = r.event_id AND e0.user_id = 0);

    -- If another deleted user already occupies (session_id, 0), preserve is_winner before dropping duplicate.
    UPDATE play_results p0
    SET is_winner = TRUE
    FROM play_results pr
    WHERE pr.user_id = OLD.user_id
      AND pr.is_winner = TRUE
      AND p0.session_id = pr.session_id
      AND p0.user_id = 0;

    DELETE FROM play_results pr
    WHERE pr.user_id = OLD.user_id
      AND EXISTS (SELECT 1 FROM play_results p0
                  WHERE p0.session_id = pr.session_id AND p0.user_id = 0);

    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_preserve_deleted_history
    BEFORE DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION preserve_deleted_user_history();

CREATE TABLE game_reviews (
    user_id     INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    game_id     INT NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,
    rating      SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     VARCHAR(1000),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, game_id)
);

-- ---------------------------------------------------------------------
-- Secondary indexes (Milestone 2, Section 6)
-- ---------------------------------------------------------------------
-- Catalog search uses name ILIKE '%text%'. A B-tree index only serves prefix matches ('text%'),
-- so the name index is a trigram GIN index (pg_trgm) that also serves a match in the middle.
CREATE INDEX idx_games_name_trgm        ON games USING gin (name gin_trgm_ops);
CREATE INDEX idx_games_players          ON games (min_players, max_players);
CREATE INDEX idx_events_start_time      ON events (start_time);
CREATE INDEX idx_venues_district        ON venues (district);
CREATE INDEX idx_collection_items_game  ON collection_items (game_id);
CREATE INDEX idx_event_reg_user         ON event_registrations (user_id);
CREATE INDEX idx_play_sessions_game     ON play_sessions (game_id);
CREATE INDEX idx_play_results_user      ON play_results (user_id);
