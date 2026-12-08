CREATE TABLE IF NOT EXISTS file_metadata (
    bucket_name VARCHAR(63) NOT NULL,
    file_name VARCHAR(1024) NOT NULL,
    file_id  UUID NOT NULL,
    date_added TIMESTAMP NOT NULL,
    PRIMARY KEY (bucket_name, file_name)
);