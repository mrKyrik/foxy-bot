-- ============================================================================
-- i18n_schema.sql -- locale preference tables (user + guild)
-- ============================================================================
-- Run order / execution notes:
--   1. Run this script ONCE as a DBA against the bot's Oracle schema
--      (scripts/i18n_schema.sql). It is idempotent: re-running it is safe.
--   2. The bot also tries to create these tables itself at startup via
--      Database._ensure_i18n_tables(), swallowing ORA-00955 ("name is
--      already used"). If neither has run yet, the bot does NOT crash:
--      locale lookups fail softly, are logged, fall back to 'en', and are
--      negatively cached for 60 seconds (see core/i18n_store.py).
--   3. This file is a deliverable for a human DBA. Bot code never executes
--      it; do not wire it into startup.
--
-- Schema (fixed):
--   user_preferences (user_id PK, locale, locale_source,
--                     locale_prompt_seen_at, updated_at)
--     locale_source IN ('explicit', 'auto', 'prompt', 'tour').
--     'explicit' / 'prompt' / 'tour' rows are NEVER overwritten by the
--     slash auto-record path (source='auto').
--   guild_preferences (guild_id PK, default_locale, updated_at)
--
-- Oracle has no CREATE TABLE IF NOT EXISTS, so each CREATE is wrapped in
-- a PL/SQL block that swallows only ORA-00955 (-955) and re-raises
-- anything else.
-- ============================================================================

BEGIN
    EXECUTE IMMEDIATE
        'CREATE TABLE user_preferences (
            user_id               VARCHAR2(20)  PRIMARY KEY,
            locale                VARCHAR2(10)  NOT NULL,
            locale_source         VARCHAR2(10)  DEFAULT ''explicit'' NOT NULL,
            locale_prompt_seen_at TIMESTAMP     NULL,
            updated_at            TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
        )';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE = -955 THEN  -- ORA-00955: name is already used (idempotent re-run)
            NULL;
        ELSE
            RAISE;
        END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE
        'CREATE TABLE guild_preferences (
            guild_id       VARCHAR2(20) PRIMARY KEY,
            default_locale VARCHAR2(10) DEFAULT ''en'',
            updated_at     TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL
        )';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE = -955 THEN  -- ORA-00955: name is already used (idempotent re-run)
            NULL;
        ELSE
            RAISE;
        END IF;
END;
/

COMMIT;

-- ============================================================================
-- End of script. Expected post-state:
--   USER_PREFERENCES  (USER_ID PK, LOCALE NOT NULL, LOCALE_SOURCE NOT NULL,
--                      LOCALE_PROMPT_SEEN_AT, UPDATED_AT NOT NULL)
--   GUILD_PREFERENCES (GUILD_ID PK, DEFAULT_LOCALE, UPDATED_AT NOT NULL)
-- ============================================================================
