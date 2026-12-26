-- Non-destructive migration for admin-controlled task submission settings.
-- Safe to run multiple times: creates a singleton row defaulting submissions
-- to CLOSED with no pre-populated Google Form URLs, enables strict RLS so only
-- the server-side `service_role` key can read or modify settings, and triggers
-- a PostgREST schema cache reload (resolves PGRST205 after creation).

CREATE TABLE IF NOT EXISTS public.submission_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    is_open BOOLEAN NOT NULL DEFAULT FALSE,
    github_form_url TEXT,
    zip_form_url TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enforce HTTPS Google Form URL format at the database layer when provided.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'submission_settings_github_url_check'
          AND conrelid = 'public.submission_settings'::regclass
    ) THEN
        ALTER TABLE public.submission_settings
            ADD CONSTRAINT submission_settings_github_url_check
            CHECK (
                github_form_url IS NULL
                OR github_form_url ~* '^https://(docs\.google\.com/forms(/[^[:space:]]*)?|forms\.gle/[^[:space:]/]+/?(\?[^[:space:]]*)?)$'
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'submission_settings_zip_url_check'
          AND conrelid = 'public.submission_settings'::regclass
    ) THEN
        ALTER TABLE public.submission_settings
            ADD CONSTRAINT submission_settings_zip_url_check
            CHECK (
                zip_form_url IS NULL
                OR zip_form_url ~* '^https://(docs\.google\.com/forms(/[^[:space:]]*)?|forms\.gle/[^[:space:]/]+/?(\?[^[:space:]]*)?)$'
            );
    END IF;
END $$;

-- Lock down direct access: students never query this table from the browser.
-- Only the Flask server using SUPABASE_SERVICE_ROLE_KEY (`service_role`) may
-- read or update submission settings.
ALTER TABLE public.submission_settings ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.submission_settings FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.submission_settings TO service_role;

DROP POLICY IF EXISTS "service_role_manage_submission_settings" ON public.submission_settings;
CREATE POLICY "service_role_manage_submission_settings"
    ON public.submission_settings
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);

-- Initialize the singleton settings row as CLOSED with no form URLs configured.
INSERT INTO public.submission_settings (id, is_open, github_form_url, zip_form_url)
VALUES (1, FALSE, NULL, NULL)
ON CONFLICT (id) DO NOTHING;

-- Refresh PostgREST schema cache so the API immediately recognizes the table.
NOTIFY pgrst, 'reload schema';
