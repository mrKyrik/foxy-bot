import logging
import os
import re
import itertools
import oracledb

class DBRow(dict):
    def __init__(self, cols, vals):
        self.vals = vals
        lower_cols = [c.lower() if isinstance(c, str) else c for c in cols]
        super().__init__(zip(lower_cols, vals))

    def __getitem__(self, key):
        if isinstance(key, int):
            return self.vals[key]
        if isinstance(key, str):
            key_lower = key.lower()
            if super().__contains__(key_lower):
                return super().__getitem__(key_lower)
        return super().__getitem__(key)

    def get(self, key, default=None):
        if isinstance(key, int):
            if 0 <= key < len(self.vals):
                return self.vals[key]
            return default
        if isinstance(key, str):
            key_lower = key.lower()
            if super().__contains__(key_lower):
                return super().get(key_lower, default)
        return super().get(key, default)

    def __contains__(self, key):
        if isinstance(key, str):
            return super().__contains__(key.lower())
        return super().__contains__(key)

    # __iter__ bilinçli olarak override edilmez: dict sözleşmesi gereği anahtarlar
    # üzerinde iterasyon yapılır (list(row) == list(row.keys())). Değerlere
    # row.values() veya indeks/anahtar erişimiyle ulaşılır.


class ExecuteResult:
    """``Database.execute()`` / ``executemany()`` sonucu: yalnızca ``rowcount``.

    ``rowcount`` sürücü semantiğini aynen taşır (bkz. oracledb 4.x
    ``Cursor.rowcount`` docstring'i; sqlite3 aynı sözleşmeyi izler):

    - INSERT / UPDATE / DELETE / MERGE: etkilenen satır sayısı (>= 0).
      Economy'nin koşullu bakiye güncellemeleri (``... AND wallet >= ?``)
      yalnızca bu dala güvenir; 0 = koşul tutmadı (yetersiz bakiye).
    - Diğer ifadeler (DDL, PL/SQL bloğu): Oracle tarafında her zaman 0;
      sqlite tarafında -1 (bilinemez). Bu yüzden rowcount'u DML-dışı
      ifadelerde başarı ölçütü olarak kullanmayın.
    - SELECT: Oracle'da o ana kadar çekilen satır sayısı (execute sonrası
      genelde 0); sqlite'ta -1.

    Değer, cursor kapanmadan ve commit'ten önce yakalanır: kapanmış bir
    Oracle cursor'ı -1 döner, bu yüzden geç okuma sessizce yanlış dala
    (yetersiz bakiye sanılması) yol açardı.
    """

    __slots__ = ("rowcount",)

    def __init__(self, rowcount=-1):
        try:
            self.rowcount = int(rowcount)
        except (TypeError, ValueError):
            self.rowcount = -1

    def __repr__(self):
        return f"ExecuteResult(rowcount={self.rowcount})"


from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
load_dotenv()

log = logging.getLogger(__name__)

WALLET_DIR = os.getenv("KUMIHO_WALLET_DIR") or os.path.join(os.path.dirname(__file__), "wallet")

TABLE_PRIMARY_KEYS = {
    "private_voice_hubs": ["guild_id"],
    "custom_forms": ["guild_id", "form_id"],
    "form_admin_roles": ["guild_id"],
    "ragepoints": ["guild_id", "user_id"],
    "level_rewards": ["guild_id", "level"],
    "suggestion_config": ["guild_id"],
    "private_voice_settings": ["user_id"],
    "command_permissions": ["guild_id", "command_name"],
    "roles": ["guild_id", "role_id"],
    "user_cache": ["user_id"],
    "channel_cache": ["channel_id"],
    "ticket_settings": ["guild_id"],
    "log_settings": ["guild_id"],
    "db_log_settings": ["guild_id"],
    "level_settings": ["guild_id"],
    "levels": ["user_id", "guild_id"],
    "saved_roles": ["user_id", "guild_id", "role_id"],
    "temp_bans": ["guild_id", "user_id"],
    "eco_bans": ["user_id", "guild_id"],
    "level_ignores": ["guild_id", "channel_id"],
    "user_current_roles": ["guild_id", "user_id", "role_id"],
    "user_preferences": ["user_id"],
    "guild_preferences": ["guild_id"],
}

def _split_sql_segments(query: str):
    """
    Sorguyu (metin, korumali_mi) segmentlerine böler.

    Korumalı segmentler: tek tırnaklı string literal'ler ('' kaçışıyla),
    çift tırnaklı identifier'lar ("" kaçışıyla) ve SQL yorumları (-- ve
    /* */). Dönüşümler yalnızca korumalı olmayan segmentlere uygulanır;
    böylece '%?%', 'level', 'LIMIT 10' gibi literal içerikleri bozulmaz
    ve literal içindeki '?' bind numaralandırmasını kaydırmaz.
    Oracle q-escape (q'[...]') desteklenmez; repoda kullanımı yok.
    """
    segments = []
    n = len(query)
    i = 0
    code_start = 0
    while i < n:
        ch = query[i]
        end = None
        if ch in ("'", '"'):
            j = i + 1
            while j < n:
                if query[j] == ch:
                    if j + 1 < n and query[j + 1] == ch:
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            end = j
        elif ch == "-" and i + 1 < n and query[i + 1] == "-":
            nl = query.find("\n", i)
            end = n if nl == -1 else nl
        elif ch == "/" and i + 1 < n and query[i + 1] == "*":
            close = query.find("*/", i + 2)
            end = n if close == -1 else close + 2
        if end is not None:
            if code_start < i:
                segments.append((query[code_start:i], False))
            segments.append((query[i:end], True))
            i = end
            code_start = i
        else:
            i += 1
    if code_start < n:
        segments.append((query[code_start:], False))
    return segments


def _apply_outside_literals(query: str, func) -> str:
    """func'ı yalnızca literal/identifier/yorum dışı segmentlere uygular."""
    return "".join(
        text if protected else func(text)
        for text, protected in _split_sql_segments(query)
    )


def _code_only(query: str) -> str:
    """Yalnızca kod segmentleri; dal tetikleyici kontrollerinde kullanılır."""
    return "".join(
        text for text, protected in _split_sql_segments(query) if not protected
    )


def _split_top_level_commas(text: str) -> list:
    """Üst seviye virgüllerden böler; korunan segment/parantez içi virgüller bölmez."""
    parts = []
    cur = ""
    depth = 0
    for seg, protected in _split_sql_segments(text):
        if protected:
            cur += seg
            continue
        for ch in seg:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
    parts.append(cur)
    return parts


def _mask_protected(text: str) -> str:
    """Korumalı segmentlerin karakterlerini boşlukla değiştirir (konumlar korunur)."""
    return "".join(
        "".join("\n" if c == "\n" else " " for c in seg) if protected else seg
        for seg, protected in _split_sql_segments(text)
    )


def _extract_balanced_group(text: str, open_index: int):
    """
    open_index'teki '(' ile başlayan dengeli grubun içini döndürür:
    (inner_text, kapanış_parantezinden_sonraki_index) ya da None.

    Derinlik yalnızca korumasız segmentlerde sayılır; literal/identifier/
    yorum içindeki parantezler grubu kesmez. Kapanış bulunamazsa (dengesiz)
    None döner — çağıran sorguyu çevirmeden bırakır.
    """
    if open_index < 0 or open_index >= len(text) or text[open_index] != "(":
        return None
    depth = 0
    offset = 0
    for seg, protected in _split_sql_segments(text):
        seg_start = offset
        offset += len(seg)
        if protected or offset <= open_index:
            continue
        start = max(seg_start, open_index) - seg_start
        for i in range(start, len(seg)):
            if seg[i] == "(":
                depth += 1
            elif seg[i] == ")":
                depth -= 1
                if depth == 0:
                    close_index = seg_start + i
                    return text[open_index + 1 : close_index], close_index + 1
    return None


class Database:
    """
    Oracle Autonomous Database için async bağlantı havuzu (connection pool) wrapper'ı.
    """

    def __init__(self) -> None:
        self.pool: oracledb.AsyncConnectionPool | None = None
        # oracledb havuzunda "açık mı" sorusunun doğrudan karşılığı yok
        # (``pool.opened`` açık *bağlantı sayısıdır), bu yüzden durumu kendimiz tutuyoruz.
        self._pool_open: bool = False

    @property
    def user_db(self):
        return self

    @property
    def admin_db(self):
        return self

    async def init(self, ensure_schema: bool = True) -> None:
        """Oracle DB Connection Pool oluştur.

        Idempotenttir: havuz zaten açıksa yeniden oluşturmaz, kapalıysa yeniden kurar.
        ``ensure_schema=False`` şema üzerinde DDL (ALTER TABLE) çalıştırmaz; testler
        canlı veritabanına karşı salt-okunur kalabilsin diye kullanılır.
        """
        if self._pool_open and self.pool is not None:
            return

        log.info("Oracle DB bağlantı havuzu başlatılıyor...")
        # Kapalı bir havuz nesnesi kalıntısı varsa temizle (DPY-1002'yi önler)
        self.pool = None
        self._pool_open = False

        load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
        load_dotenv()

        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        dsn = os.getenv("DB_DSN")

        # Sadece thin mode ile bağlan
        try:
            self.pool = oracledb.create_pool_async(
                user=user,
                password=password,
                dsn=dsn,
                min=2,
                max=20,
                increment=2,
                config_dir=WALLET_DIR,
                wallet_location=WALLET_DIR,
                wallet_password=password
            )
            log.info("Oracle Autonomous DB bağlantı havuzu başarıyla oluşturuldu!")
            self._pool_open = True
            if ensure_schema:
                await self._ensure_channel_cache_columns()
                await self._ensure_i18n_tables()
                await self._ensure_welcome_settings()
        except Exception as e:
            self.pool = None
            self._pool_open = False
            log.error(f"Oracle DB Bağlantı Hatası: {e}")
            raise

    def is_pool_open(self) -> bool:
        """Havuz gerçekten kullanılabilir mi? (None ya da kapatılmış havuz için False)"""
        return self.pool is not None and self._pool_open

    async def _ensure_channel_cache_columns(self) -> None:
        """channel_cache.deleted_at yoksa ekle (soft-delete için). İdempotent."""
        try:
            await self.execute("ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)")
            log.info("channel_cache.deleted_at kolonu eklendi.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error(f"channel_cache.deleted_at eklenemedi: {e}")

    async def _ensure_i18n_tables(self) -> None:
        """Create the i18n preference tables when missing. Idempotent.

        Copies the ``_ensure_channel_cache_columns`` pattern: attempt the
        CREATE TABLE, swallow ORA-00955 ("name is already used"), log any
        other error, and never raise -- a missing i18n table must not block
        bot startup (locale resolution falls back to ``en``). Oracle has no
        ``IF NOT EXISTS`` for CREATE TABLE, so the error is the guard.
        """
        ddl_statements = (
            (
                "user_preferences",
                "CREATE TABLE user_preferences "
                "(user_id VARCHAR2(20) PRIMARY KEY, locale VARCHAR2(10) NOT NULL, "
                "locale_source VARCHAR2(10) DEFAULT 'explicit' NOT NULL, "
                "locale_prompt_seen_at TIMESTAMP NULL, "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
            (
                "guild_preferences",
                "CREATE TABLE guild_preferences "
                "(guild_id VARCHAR2(20) PRIMARY KEY, "
                "default_locale VARCHAR2(10) DEFAULT 'en', "
                "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)",
            ),
        )
        for table, ddl in ddl_statements:
            try:
                await self.execute(ddl)
                log.info("%s table created by _ensure_i18n_tables.", table)
            except Exception as e:
                msg = str(e)
                if "00955" in msg or "already exists" in msg.lower():
                    pass
                else:
                    log.error("%s table could not be created: %s", table, e)

    async def _ensure_welcome_settings(self) -> None:
        """Create the per-guild welcome settings table when missing.

        Idempotent, copies ``_ensure_i18n_tables``: CREATE TABLE is
        attempted and ORA-00955 ("name already used") swallowed; any
        other error is logged and never raised -- a missing table must
        not block startup (welcome flow falls back to the fixed text /
        automatic channel). This runs only from ``connect()``; no
        schema change is applied to a live DB by hand here.
        """
        ddl = (
            "CREATE TABLE welcome_settings "
            "(guild_id VARCHAR2(20) PRIMARY KEY, "
            "welcome_channel_id VARCHAR2(20) NULL, "
            "welcome_message VARCHAR2(1000) NULL, "
            "updated_at TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL)"
        )
        try:
            await self.execute(ddl)
            log.info("welcome_settings table created by _ensure_welcome_settings.")
        except Exception as e:
            msg = str(e)
            if "00955" in msg or "already exists" in msg.lower():
                pass
            else:
                log.error("welcome_settings table could not be created: %s", e)

    async def get_welcome_settings(self, guild_id) -> tuple[str | None, str | None] | None:
        """Return ``(welcome_channel_id, welcome_message)`` or None if unset."""
        row = await self.fetchone(
            "SELECT welcome_channel_id, welcome_message FROM welcome_settings WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            channel_id = row["welcome_channel_id"]
            message = row["welcome_message"]
        except (KeyError, IndexError, TypeError):
            channel_id = row[0]
            message = row[1]
        return (
            str(channel_id) if channel_id is not None else None,
            str(message) if message is not None else None,
        )

    async def set_welcome_settings(self, guild_id, channel_id=None, message=None) -> None:
        """Upsert a guild's welcome settings (INSERT OR REPLACE -> MERGE).

        Empty/blank values are stored as NULL, which the welcome flow
        treats exactly like "no setting" (fixed text / automatic channel).
        """
        channel_value = str(channel_id) if channel_id not in (None, "") else None
        text = str(message).strip() if message is not None else ""
        message_value = text if text else None
        await self.execute(
            "INSERT OR REPLACE INTO welcome_settings "
            "(guild_id, welcome_channel_id, welcome_message, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), channel_value, message_value,
        )

    # ------------------------------------------------------------------
    # Locale preference accessors (i18n_store is the caching layer above)
    # ------------------------------------------------------------------

    async def get_user_locale(self, user_id) -> tuple[str, str] | None:
        """Return ``(locale, locale_source)`` for a user, or None if unset."""
        row = await self.fetchone(
            "SELECT locale, locale_source FROM user_preferences WHERE user_id = ?",
            str(user_id),
        )
        if row is None:
            return None
        try:
            locale = row["locale"]
            source = row["locale_source"]
        except (KeyError, IndexError, TypeError):
            locale = row[0]
            source = row[1]
        if locale is None:
            return None
        return str(locale), str(source) if source else "explicit"

    async def set_user_locale(self, user_id, locale: str, source: str = "explicit") -> None:
        """Upsert a user's locale preference (INSERT OR REPLACE -> MERGE).

        ``locale_prompt_seen_at`` is deliberately not listed: MERGE only
        updates listed non-PK columns, so an upsert preserves the flag.
        """
        await self.execute(
            "INSERT OR REPLACE INTO user_preferences "
            "(user_id, locale, locale_source, updated_at) "
            "VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(user_id), str(locale), str(source),
        )

    async def mark_locale_prompt_seen(self, user_id) -> None:
        """Stamp ``locale_prompt_seen_at`` for a user (no-op without a row)."""
        await self.execute(
            "UPDATE user_preferences SET locale_prompt_seen_at = SYSTIMESTAMP, "
            "updated_at = SYSTIMESTAMP WHERE user_id = ?",
            str(user_id),
        )

    async def get_guild_locale(self, guild_id) -> str | None:
        """Return a guild's default locale, or None if unset."""
        row = await self.fetchone(
            "SELECT default_locale FROM guild_preferences WHERE guild_id = ?",
            str(guild_id),
        )
        if row is None:
            return None
        try:
            value = row["default_locale"]
        except (KeyError, IndexError, TypeError):
            value = row[0]
        return str(value) if value is not None else None

    async def set_guild_locale(self, guild_id, locale: str) -> None:
        """Upsert a guild's default locale (INSERT OR REPLACE -> MERGE)."""
        await self.execute(
            "INSERT OR REPLACE INTO guild_preferences "
            "(guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
            str(guild_id), str(locale),
        )

    async def close(self) -> None:
        """Bot kapanırken havuzu temizle.

        Havuz kapatıldıktan sonra ``self.pool`` None'a çekilir; aksi halde kapalı
        havuz nesnesi "açık" sanılıp sonraki acquire çağrıları
        ``DPY-1002: connection pool is not open`` ile patlar.
        """
        pool = self.pool
        self.pool = None
        self._pool_open = False
        if pool is not None:
            try:
                await pool.close()
            except Exception as e:
                log.warning(f"Oracle bağlantı havuzu kapatılırken hata: {e}")
        log.info("Oracle DB bağlantıları kapatıldı.")

    def _translate_query(self, query: str) -> str:
        """
        SQLite sorgularını Oracle uyumlu hale getirir:
        - '?' -> ':1, :2'
        - 'LIMIT 1' -> 'FETCH FIRST 1 ROWS ONLY'
        - 'INSERT OR REPLACE INTO' -> 'MERGE INTO'
        - 'INSERT OR IGNORE INTO' -> 'BEGIN INSERT ... EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;'
        - 'ON CONFLICT DO UPDATE SET' -> 'MERGE INTO'
        - 'level' sütununu "LEVEL" olarak tırnaklar.
        String literal / çift tırnaklı identifier / yorum içindeki metin
        hiçbir dönüşümden geçmez (bkz. _split_sql_segments); LIMIT ->
        FETCH FIRST davranışı eskisiyle aynıdır.
        """
        # LIMIT N -> FETCH FIRST N ROWS ONLY
        # LIMIT ? -> FETCH FIRST ? ROWS ONLY
        # (literal koruması: 'LIMIT 10' metni bir string içinde çevrilmez)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\bLIMIT\s+(\d+)\b', r'FETCH FIRST \1 ROWS ONLY', seg),
        )
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\bLIMIT\s+\?', r'FETCH FIRST ? ROWS ONLY', seg),
        )

        # INSERT OR REPLACE INTO -> MERGE INTO
        # Tetikleyici yalnızca kod segmentlerine bakılır; literal içindeki
        # "INSERT OR REPLACE INTO" metni yanlış dala sokmaz.
        if "INSERT OR REPLACE INTO" in _code_only(query).upper():
            # Dengeli parantez + literal farkındalığıyla çıkar: VALUES içindeki
            # f(1,2) gibi iç içe parantezler ya da 'x)y' literalleri grubu
            # erken kesmemeli. Başlık, korumalı segmentler maskelenmiş metinde
            # aranır (konumlar orijinalle aynı); gruplar _extract_balanced_group
            # ile, iç bölme mevcut _split_top_level_commas ile yapılır.
            # Dengesiz/eksik grupta sorgu çevirmeden bırakılır (eski fallthrough).
            masked = _mask_protected(query)
            header = re.search(
                r'(?is)INSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)\s*\(', masked
            )
            table = cols_inner = vals_inner = None
            if header:
                cols_group = _extract_balanced_group(query, header.end() - 1)
                if cols_group:
                    cols_inner, after_cols = cols_group
                    values_match = re.match(
                        r'(?is)\s*VALUES\s*\(', masked[after_cols:]
                    )
                    if values_match:
                        vals_group = _extract_balanced_group(
                            query, after_cols + values_match.end() - 1
                        )
                        if vals_group:
                            vals_inner, _after_vals = vals_group
                            table = header.group(1).strip()
            if table is not None and cols_inner is not None and vals_inner is not None:
                cols = [c.strip() for c in _split_top_level_commas(cols_inner)]
                vals = [v.strip() for v in _split_top_level_commas(vals_inner)]

                pk_cols = TABLE_PRIMARY_KEYS.get(table.lower(), [cols[0]])
                upd_cols = [c for c in cols if c.lower() not in [pk.lower() for pk in pk_cols]]

                using_cols = [f"{v} as {c}" for c, v in zip(cols, vals)]
                using_str = "SELECT " + ", ".join(using_cols) + " FROM DUAL"

                on_cond = " AND ".join(f"t.{pk} = s.{pk}" for pk in pk_cols)
                matched_clause = f"WHEN MATCHED THEN UPDATE SET {', '.join(f't.{c} = s.{c}' for c in upd_cols)}" if upd_cols else ""

                query = f"""
                MERGE INTO {table} t
                USING ({using_str}) s
                ON ({on_cond})
                {matched_clause}
                WHEN NOT MATCHED THEN INSERT ({', '.join(cols)}) VALUES ({', '.join('s.'+c for c in cols)})
                """

        # INSERT OR IGNORE -> PL/SQL blok
        elif "INSERT OR IGNORE" in _code_only(query).upper():
            query = re.sub(r'(?is)INSERT\s+OR\s+IGNORE\s+INTO\s+(.*?)(?:;|\s*$)', r'BEGIN INSERT INTO \1; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;', query)

        # ON CONFLICT DO UPDATE SET -> MERGE INTO
        elif "ON CONFLICT" in _code_only(query).upper():
            match = re.search(r'(?is)INSERT\s+INTO\s+(\w+)\s*\((.*?)\)\s*VALUES\s*\((.*?)\)\s*ON\s+CONFLICT\s*\((.*?)\)\s*DO\s+UPDATE\s+SET\s+(.*)', query)
            if match:
                table = match.group(1)
                cols = [c.strip() for c in _split_top_level_commas(match.group(2))]
                vals = [v.strip() for v in _split_top_level_commas(match.group(3))]
                conflicts = [c.strip() for c in _split_top_level_commas(match.group(4))]
                updates = match.group(5)

                using_cols = []
                for i, (col, val) in enumerate(zip(cols, vals)):
                    using_cols.append(f"{val} as {col}")
                using_str = "SELECT " + ", ".join(using_cols) + " FROM DUAL"

                on_cond = " AND ".join(f"t.{c} = s.{c}" for c in conflicts)
                upd_str = _apply_outside_literals(updates, lambda seg: seg.replace("excluded.", "s."))

                query = (
                    f"MERGE INTO {table} t "
                    f"USING ({using_str}) s "
                    f"ON ({on_cond}) "
                    f"WHEN MATCHED THEN UPDATE SET {upd_str} "
                    f"WHEN NOT MATCHED THEN INSERT ({', '.join(cols)}) VALUES ({', '.join('s.'+c for c in cols)})"
                )

        # Oracle'da LEVEL reserved word olduğu için sorgulardaki level kelimesini "LEVEL" yap
        # (literal/identifier içi korunur: 'level', "LEVEL", -- level dokunulmaz;
        #  \b sınırı levels/level_rewards/permission_level'ı eskisi gibi vurmaz)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'(?i)\blevel\b', '"LEVEL"', seg),
        )

        # ? -> :1, :2, :3  (literal içindeki '?' sayaç tüketmez)
        counter = itertools.count(1)
        query = _apply_outside_literals(
            query,
            lambda seg: re.sub(r'\?', lambda _: f":{next(counter)}", seg),
        )
        return query

    async def execute(self, query: str, *args) -> ExecuteResult:
        """DB'de INSERT/UPDATE/DELETE çalıştır, commit et ve sonucu döndür.

        Dönüş: ``ExecuteResult``; ``.rowcount`` çağranların koşullu
        güncellemelerde güvendiği etkilenen satır sayısıdır (yok sayan
        çağrılar için güvenli genişletme). rowcount commit'ten ve cursor
        kapanışından ÖNCE yakalanır (bkz. ``ExecuteResult``).
        """
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)
                rowcount = getattr(cursor, "rowcount", -1)
                await conn.commit()
                return ExecuteResult(rowcount)

    async def fetchone(self, query: str, *args) -> dict | None:
        """DB'den tek satır döndür. aiosqlite.Row gibi dict döndürür."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            conn.autocommit = False
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)

                columns = [col[0].lower() for col in cursor.description] if cursor.description else []
                cursor.rowfactory = lambda *vals: DBRow(columns, vals)

                return await cursor.fetchone()

    async def fetchall(self, query: str, *args) -> list[dict]:
        """DB'den tüm satırları döndür."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(query, args)

                columns = [col[0].lower() for col in cursor.description] if cursor.description else []
                cursor.rowfactory = lambda *vals: DBRow(columns, vals)

                return await cursor.fetchall()

    async def executemany(self, query: str, data: list) -> ExecuteResult:
        """DB'de toplu INSERT/UPDATE; ``execute()`` ile aynı sonucu döndürür."""
        query = self._translate_query(query)
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.executemany(query, data)
                rowcount = getattr(cursor, "rowcount", -1)
                await conn.commit()
                return ExecuteResult(rowcount)

    # ------------------------------------------------------------------
    # Spesifik Log Fonksiyonları
    # ------------------------------------------------------------------

    async def log_admin_event(
        self,
        guild_id: int,
        admin_id: int,
        action_type: str,
        target_id: int,
        reason: str = "Belirtilmedi",
    ) -> None:
        log.info(
            "ADMIN ACTION | guild=%s | %s | admin=%s | target=%s | reason=%s",
            guild_id, action_type, admin_id, target_id, reason,
        )

        await self.execute(
            """
            INSERT INTO admin_events (guild_id, admin_id, action_type, target_id, reason, timestamp)
            VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
            """,
            str(guild_id), str(admin_id), action_type, str(target_id), reason,
        )

    async def log_db_event(
        self,
        guild_id,
        event_type,
        setting_key,
        user_id,
        details,
        channel_id=None
    ) -> None:
        if setting_key:
            try:
                row = await self.fetchone(
                    "SELECT * FROM db_log_settings WHERE guild_id=?", str(guild_id)
                )
                if row:
                    if setting_key in row and row[setting_key] != 1:
                        return
                else:
                    try:
                        await self.execute("INSERT OR IGNORE INTO db_log_settings (guild_id) VALUES (?)", str(guild_id))
                    except Exception as e:
                        log.warning("db_log_settings INSERT OR IGNORE hatası: %s", e)
            except Exception as e:
                log.error("log_db_event ayar kontrol hatası: %s", e)

        import json
        # İsim snapshot'ı: kanal sonradan silinse bile logdaki isim çözülebilsin.
        if channel_id and isinstance(details, dict) and not details.get("channel_name"):
            try:
                _row = await self.fetchone("SELECT channel_name FROM channel_cache WHERE channel_id = ?", str(channel_id))
                if _row and _row[0]:
                    details = {**details, "channel_name": _row[0]}
            except Exception as e:
                log.warning("log_db_event kanal adı snapshot hatası: %s", e)
        details_str = json.dumps(details, ensure_ascii=False) if isinstance(details, dict) else str(details)

        try:
            await self.execute(
                """
                INSERT INTO db_event_logs (guild_id, event_type, user_id, details, channel_id, timestamp)
                VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
                """,
                str(guild_id),
                event_type,
                str(user_id) if user_id else None,
                details_str,
                str(channel_id) if channel_id else None,
            )
        except Exception as e:
            log.error("log_db_event hatası: %s", e)

    async def log_db_events_bulk(self, events: list) -> None:
        import json
        insert_data = []
        for ev in events:
            guild_id, event_type, user_id, details, channel_id = ev
            # Tekli yoldaki (:309) snapshot'ın aynısı: bulk log da isim gömsün.
            if channel_id and isinstance(details, dict) and not details.get("channel_name"):
                try:
                    _row = await self.fetchone("SELECT channel_name FROM channel_cache WHERE channel_id = ?", str(channel_id))
                    if _row and _row[0]:
                        details = {**details, "channel_name": _row[0]}
                except Exception as e:
                    log.warning("log_db_events_bulk kanal adı snapshot hatası: %s", e)
            details_str = json.dumps(details, ensure_ascii=False) if isinstance(details, dict) else str(details)

            insert_data.append((
                str(guild_id),
                event_type,
                str(user_id) if user_id else None,
                details_str,
                str(channel_id) if channel_id else None
            ))

        try:
            await self.executemany(
                """
                INSERT INTO db_event_logs (guild_id, event_type, user_id, details, channel_id, timestamp)
                VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)
                """,
                insert_data
            )
        except Exception as e:
            log.error(f"log_db_events_bulk hatası: {e}")

    async def update_user_cache(self, user_id: str, username: str, avatar_url: str | None) -> None:
        try:
            query = """
            MERGE INTO user_cache t
            USING (SELECT :1 as user_id, :2 as username, :3 as avatar_url FROM DUAL) s
            ON (t.user_id = s.user_id)
            WHEN MATCHED THEN
                UPDATE SET t.username = s.username, t.avatar_url = s.avatar_url, t.updated_at = SYSTIMESTAMP
            WHEN NOT MATCHED THEN
                INSERT (user_id, username, avatar_url) VALUES (s.user_id, s.username, s.avatar_url)
            """
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (str(user_id), username, avatar_url))
                    await conn.commit()
        except Exception as e:
            log.error(f"update_user_cache hatası: {e}")

    async def update_channel_cache(self, guild_id: str, channel_id: str, channel_name: str) -> None:
        try:
            query = """
            MERGE INTO channel_cache t
            USING (SELECT :1 as channel_id, :2 as guild_id, :3 as channel_name FROM DUAL) s
            ON (t.channel_id = s.channel_id)
            WHEN MATCHED THEN
                UPDATE SET t.guild_id = s.guild_id, t.channel_name = s.channel_name, t.updated_at = SYSTIMESTAMP, t.deleted_at = NULL
            WHEN NOT MATCHED THEN
                INSERT (channel_id, guild_id, channel_name) VALUES (s.channel_id, s.guild_id, s.channel_name)
            """
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (str(channel_id), str(guild_id), channel_name))
                    await conn.commit()
        except Exception as e:
            log.error(f"update_channel_cache hatası: {e}")

    async def bulk_sync_channel_cache(self, guild_id: str, channels: list[tuple[str, str]]) -> None:
        # Soft-delete: artık listede olmayan kanalların satırı silinmez, deleted_at işaretlenir.
        # Böylece geçmiş loglardaki isimler JOIN ile çözülmeye devam eder.
        for channel_id, channel_name in channels:
            await self.update_channel_cache(str(guild_id), str(channel_id), channel_name)
        try:
            if channels:
                placeholders = ", ".join("?" for _ in channels)
                params = [str(guild_id)] + [str(c[0]) for c in channels]
                await self.execute(
                    f"UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE guild_id = ? AND deleted_at IS NULL AND channel_id NOT IN ({placeholders})",
                    *params,
                )
            else:
                await self.execute(
                    "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE guild_id = ? AND deleted_at IS NULL",
                    str(guild_id),
                )
        except Exception as e:
            log.error(f"bulk_sync_channel_cache soft-delete hatası: {e}")

    async def mark_channel_deleted(self, channel_id: str) -> None:
        try:
            await self.execute(
                "UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL",
                str(channel_id),
            )
        except Exception as e:
            log.error(f"mark_channel_deleted hatası: {e}")

    async def update_role_cache(self, guild_id: str, role_id: str, role_name: str) -> None:
        try:
            await self.execute(
                "INSERT OR IGNORE INTO roles (guild_id, role_id, role_name) VALUES (?, ?, ?)",
                str(guild_id), str(role_id), role_name
            )
        except Exception as e:
            log.error(f"update_role_cache hatası: {e}")

    async def sync_user_roles_bulk(self, guild_id: str, data: list) -> None:
        """
        Kullanıcıların anlık rollerini toplu olarak günceller.
        data = [(guild_id, user_id, role_id, role_name), ...]
        """
        try:
            await self.execute("DELETE FROM user_current_roles WHERE guild_id=?", str(guild_id))
            await self.executemany(
                "INSERT INTO user_current_roles (guild_id, user_id, role_id, role_name) VALUES (?, ?, ?, ?)",
                data
            )
        except Exception as e:
            log.error(f"sync_user_roles_bulk hatası: {e}")

    async def add_user_role(self, guild_id: str, user_id: str, role_id: str, role_name: str) -> None:
        try:
            await self.execute(
                "INSERT OR IGNORE INTO user_current_roles (guild_id, user_id, role_id, role_name) VALUES (?, ?, ?, ?)",
                str(guild_id), str(user_id), str(role_id), role_name
            )
        except Exception as e:
            log.error(f"add_user_role hatası: {e}")

    async def remove_user_role(self, guild_id: str, user_id: str, role_id: str) -> None:
        try:
            await self.execute(
                "DELETE FROM user_current_roles WHERE guild_id=? AND user_id=? AND role_id=?",
                str(guild_id), str(user_id), str(role_id)
            )
        except Exception as e:
            log.error(f"remove_user_role hatası: {e}")

    async def clear_user_roles(self, guild_id: str, user_id: str) -> None:
        try:
            await self.execute(
                "DELETE FROM user_current_roles WHERE guild_id=? AND user_id=?",
                str(guild_id), str(user_id)
            )
        except Exception as e:
            log.error(f"clear_user_roles hatası: {e}")

    async def fetch_admin_events(
        self, guild_id: int, target_id: int | None = None, limit: int = 10,
        since: str | None = None,
    ) -> list[dict]:
        """Bir sunucunun mod eylem geçmişini döndür, isteğe bağlı hedef filtresi ile.

        `since` (`YYYY-MM-DD HH:MM:SS`) verilirse yalnız o andan sonraki
        kayıtlar döner; verilmezse davranış eskisiyle birebir aynıdır.
        """
        where = "guild_id = ?"
        params: list = [str(guild_id)]
        if target_id:
            where += " AND target_id = ?"
            params.append(str(target_id))
        if since:
            where += " AND timestamp >= ?"
            params.append(str(since))
        return await self.fetchall(
            f"""
            SELECT * FROM admin_events
            WHERE {where}
            ORDER BY timestamp DESC FETCH FIRST {limit} ROWS ONLY
            """,
            *params,
        )

