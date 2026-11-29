CREATE TABLE accounts (
    id      integer PRIMARY KEY,
    name    text    NOT NULL,
    balance integer NOT NULL,
    version integer NOT NULL DEFAULT 0
);

CREATE TABLE bookings (
    room_id integer NOT NULL,
    night   date    NOT NULL,
    UNIQUE (room_id, night)
);

