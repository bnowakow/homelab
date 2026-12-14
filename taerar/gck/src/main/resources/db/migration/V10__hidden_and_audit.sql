-- A REVIEW case the user hid for now. hidden_reason is the reason typed by the user, null means visible.
alter table incident add column hidden_reason text;
alter table incident add column hidden_at timestamptz;

-- Every action taken by the user in the panel. Rows are not tied to incident by a foreign key,
-- so the history survives when a case is merged or deleted. details holds only what is needed to understand
-- the action and never the plate number, correspondence address or photos.
create table audit_log (
    id bigserial primary key,
    at timestamptz not null default clock_timestamp(),
    action text not null,
    incident_id bigint,
    details jsonb not null default '{}'
);
create index audit_log_incident on audit_log(incident_id, at);
create index audit_log_at on audit_log(at);
