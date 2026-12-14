-- When the form was filled and submission attempted. Used to recognise an already accepted report
-- if the app stops before the confirmation is read.
alter table incident add column draft_at timestamptz;
update incident set draft_at = current_timestamp - interval '12 hours' where state = 'DRAFT';
