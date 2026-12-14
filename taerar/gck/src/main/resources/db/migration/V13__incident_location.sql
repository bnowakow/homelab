alter table incident
    add column street text,
    add column custom_building text,
    add constraint incident_custom_address check (
        (street is null and custom_building is null) or
        (street is not null and custom_building is not null and
            char_length(btrim(street)) between 1 and 120 and char_length(btrim(custom_building)) between 1 and 30)
    ),
    drop constraint incident_check,
    add constraint incident_report_fields check (
        state in ('REVIEW','SKIP') or (
            (street is not null or (bay is not null and building is not null)) and
            brand <> '' and plate <> '' and hours is not null
        )
    );
