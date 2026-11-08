CREATE TABLE IF NOT EXISTS submissions (
  id uuid PRIMARY KEY,
  submission_key uuid NOT NULL UNIQUE,
  answers jsonb NOT NULL CHECK (jsonb_typeof(answers) = 'object'),
  d1 numeric NOT NULL CHECK (d1 BETWEEN 1 AND 5),
  d2 numeric NOT NULL CHECK (d2 BETWEEN 1 AND 5),
  d3 numeric NOT NULL CHECK (d3 BETWEEN 1 AND 5),
  sjt_scores jsonb NOT NULL CHECK (jsonb_typeof(sjt_scores) = 'object'),
  sjt_total smallint NOT NULL CHECK (sjt_total BETWEEN 0 AND 5),
  persona_code text NOT NULL CHECK (persona_code ~ '^[HL]{3}$'),
  persona_name text NOT NULL,
  questionnaire_version text NOT NULL,
  scoring_version text NOT NULL,
  data_source text NOT NULL CHECK (data_source IN ('local_test', 'research')),
  submission_status text NOT NULL DEFAULT 'complete' CHECK (submission_status = 'complete'),
  quality_status text NOT NULL DEFAULT 'unreviewed' CHECK (quality_status IN ('unreviewed', 'included', 'excluded')),
  submitted_at timestamptz NOT NULL DEFAULT now()
);
