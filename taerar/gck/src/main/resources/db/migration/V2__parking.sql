create table incident (
 id bigint generated always as identity primary key,
 taken timestamptz not null,
 brand text not null, plate text not null,
 bay integer check (bay between 1 and 6),
 building text, hours text,
 state text not null default 'REVIEW' check (state in ('REVIEW','READY','OPENING','DRAFT','ERROR','SENT','SKIP')),
 notified boolean not null default false,
 revision bigint not null default 0,
 check (state in ('REVIEW','SKIP') or
   (bay is not null and building is not null and brand <> '' and plate <> '' and hours is not null))
);
create table photo (
 asset text primary key,
 incident_id bigint not null references incident(id),
 taken timestamptz not null, jpeg bytea not null, selected boolean not null default true
);
create index photo_incident on photo(incident_id);
create index incident_queue on incident(state,taken);
