alter table incident add column sent_at timestamptz;
-- Old SENT rows have no reliable submission time. Start a conservative wait on upgrade.
update incident set sent_at = current_timestamp where state = 'SENT';
alter table incident add constraint incident_sent_time check ((state = 'SENT') = (sent_at is not null));
create index incident_sent_at on incident(sent_at) where sent_at is not null;
