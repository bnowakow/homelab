-- Where the brand came from: AUTO is the automatic proposal, MANUAL was typed or changed in the panel.
alter table incident add column brand_source text not null default 'AUTO' check (brand_source in ('AUTO','MANUAL'));
