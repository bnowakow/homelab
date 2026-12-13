alter table incident add column gck_report bigint unique;
alter table incident add column photos_archived_at timestamptz;
