-- 001_web_sessions.sql — kalici web_sessions oturum tablosu (P1-6 takip)
-- Durum: SEMA ONAYLI. Bu script KOD tarafindan calistirilmaz; insan/DBA kosar.
--
-- Kosma (Oracle wallet'li ortamda, dogru sema kullanicisiyken):
--   sqlplus /nolog  ->  CONNECT <user>/<pass>@<dsn>
--   @web/api/migrations/001_web_sessions.sql
-- veya SQLcl/SQL Developer ile ayni dosya.
--
-- Idempotenttir: tablo/index zaten varsa ORA-00955 yakalanir, ikinci kosu guvenli.
-- Rollback: DROP TABLE web_sessions;  (uygulama bellek fallback'e doner)

BEGIN
    EXECUTE IMMEDIATE '
        CREATE TABLE web_sessions (
            sid               VARCHAR2(64)  NOT NULL,
            user_id           VARCHAR2(32)  NOT NULL,
            access_token_enc  VARCHAR2(1024) NOT NULL,
            refresh_token_enc VARCHAR2(1024),
            access_expires_at TIMESTAMP     NOT NULL,
            expires_at        TIMESTAMP     NOT NULL,
            created_at        TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
            last_refreshed_at TIMESTAMP,
            CONSTRAINT pk_web_sessions PRIMARY KEY (sid)
        )';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;  -- -955: ORA-00955 zaten var
END;
/

BEGIN
    EXECUTE IMMEDIATE 'CREATE INDEX ix_web_sessions_user ON web_sessions (user_id)';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'CREATE INDEX ix_web_sessions_exp ON web_sessions (expires_at)';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

COMMIT;

-- Dogrulama: SELECT table_name FROM user_tables WHERE table_name = 'WEB_SESSIONS';
