-- ============================================================
--  NutriAI Tracker — расширения PostgreSQL
--  Выполняется автоматически при первом запуске контейнера.
-- ============================================================

-- gen_random_uuid() для первичных ключей
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- CITEXT: регистронезависимый Email
CREATE EXTENSION IF NOT EXISTS citext;
