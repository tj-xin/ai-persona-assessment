ALTER TABLE submissions
  ADD COLUMN consent_version text,
  ADD COLUMN consent_at timestamptz,
  ADD CONSTRAINT submissions_consent_pair CHECK (
    (consent_version IS NULL) = (consent_at IS NULL)
  ),
  ADD CONSTRAINT submissions_research_consent CHECK (
    data_source <> 'research' OR consent_version IS NOT NULL
  ) NOT VALID;
