create table notice (
    key text primary key,
    message text not null,
    raised timestamptz not null default clock_timestamp()
);
