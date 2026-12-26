-- Non-destructive migration for admin-managed Learning Resources task lists.
-- Safe to run multiple times: creates the table only if missing and seeds
-- the previously hardcoded Google Drive links without overwriting edits.

CREATE TABLE IF NOT EXISTS public.task_lists (
    id BIGSERIAL PRIMARY KEY,
    domain TEXT NOT NULL UNIQUE,
    url TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enforce HTTPS-only URLs at the database layer as well (matches app validation).
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'task_lists_url_https_check'
    ) THEN
        ALTER TABLE public.task_lists
            ADD CONSTRAINT task_lists_url_https_check
            CHECK (url ~* '^https://[^[:space:]]+$');
    END IF;
END $$;

-- Seed the existing hardcoded Google Drive task-list links.
-- Graphic & UI/UX Design previously had a placeholder href="#" and is
-- intentionally omitted here so admins can add its real URL from /admin-panel.
INSERT INTO public.task_lists (domain, url, sort_order)
VALUES
    ('Python Development', 'https://drive.google.com/file/d/1hjhXHFTyx58QIkS2GotG0uQT-xfRaKML/view?usp=sharing', 10),
    ('Front-End Development', 'https://drive.google.com/file/d/1rOtoHBL-oZW-I8buTX_cECNCgyl81HWM/view?usp=sharing', 20),
    ('Back-End Development', 'https://drive.google.com/file/d/1glv5WHm1Qh3vqdZPN-mEyJeISoZY60Mw/view?usp=sharing', 30),
    ('Basic Web Development', 'https://drive.google.com/file/d/1LfO0YIQQaQ6F3B9bwEMMcCwYs9x8g0Tl/view?usp=sharing', 40),
    ('AI / ML', 'https://drive.google.com/file/d/1RSY7Xc9WHRi61Fn4-UHPUOCGBoSnQHX_/view?usp=sharing', 50),
    ('Java Development', 'https://drive.google.com/file/d/1Jgma9tPz_mFtfHuE_61hr-zgMYexTEkC/view?usp=sharing', 60),
    ('Full Stack Development', 'https://drive.google.com/file/d/19PbmfGCJ12MjKyo4miW0pA-Qw-xNTg5h/view?usp=sharing', 70),
    ('Data Science', 'https://drive.google.com/file/d/1nLRKQQXSrRZDjkQmu-8u93-Dv_nrTqsY/view?usp=sharing', 80)
ON CONFLICT (domain) DO NOTHING;
