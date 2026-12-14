-- Photo pairs the user separated with "Rozdziel na dwie sprawy". Automatic merging never joins two cases
-- that hold such a pair, even after later merges move the photos between cases. asset_a < asset_b.
create table merge_block (
    asset_a text not null,
    asset_b text not null,
    primary key (asset_a, asset_b),
    check (asset_a < asset_b)
);
