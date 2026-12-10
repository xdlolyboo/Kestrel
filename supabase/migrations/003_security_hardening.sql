-- Security hardening for Supabase advisors:
-- 1. Pin immutable search_path on set_companies_updated_at trigger function
-- 2. Prevent anon/authenticated PostgREST RPC execution of SECURITY DEFINER event trigger function rls_auto_enable

CREATE OR REPLACE FUNCTION public.set_companies_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'rls_auto_enable'
    ) THEN
        REVOKE EXECUTE ON FUNCTION public.rls_auto_enable() FROM PUBLIC, anon, authenticated;
    END IF;
END;
$$;
