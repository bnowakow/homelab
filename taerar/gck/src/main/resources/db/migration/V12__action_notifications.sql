alter table incident add column error_notified boolean not null default false;
alter table notice add column notified boolean not null default false;
