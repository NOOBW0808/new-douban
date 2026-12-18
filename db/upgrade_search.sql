-- Safe to repeat on a P17 database. Run as owner.
CREATE INDEX IF NOT EXISTS snapshots_chars ON public.source_snapshots USING gin
    (string_to_array(lower(normalize(title, NFC)), NULL));
