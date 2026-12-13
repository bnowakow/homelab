alter table photo
    add column latitude double precision,
    add column longitude double precision,
    add constraint photo_gps_pair check (
        (latitude is null and longitude is null) or
        (latitude is not null and longitude is not null and
         latitude between -90 and 90 and longitude between -180 and 180
         and (latitude <> 0 or longitude <> 0))
    );
