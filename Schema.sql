-- Manager 
CREATE TABLE Manager (
    ssn VARCHAR(20) PRIMARY KEY,
    name VARCHAR NOT NULL,
    email VARCHAR UNIQUE
);

-- Address (composite key)
CREATE TABLE Address (
    st_name VARCHAR,
    addr_num VARCHAR,
    city VARCHAR,
    PRIMARY KEY (st_name, addr_num, city)
);

-- Hotel 
CREATE TABLE Hotel (
    hotel_id INT PRIMARY KEY,
    name VARCHAR NOT NULL,
    st_name VARCHAR,
    addr_num VARCHAR,
    city VARCHAR,
    UNIQUE (st_name, addr_num, city),
    FOREIGN KEY (st_name, addr_num, city)
        REFERENCES Address(st_name, addr_num, city)
);

-- Room 
CREATE TABLE Room (
    hotel_id INT,
    room_num INT,
    num_windw INT,
    year_ren INT,
    type_access VARCHAR,
    PRIMARY KEY (hotel_id, room_num),
    FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id) ON DELETE CASCADE
);

-- Client 
CREATE TABLE Client (
    client_id INT PRIMARY KEY,
    name VARCHAR NOT NULL,
    email VARCHAR UNIQUE
);

-- Client_Address (client must have at least one — enforced at app level)
CREATE TABLE Client_Address (
    client_id INT,
    st_name VARCHAR,
    addr_num VARCHAR,
    city VARCHAR,
    PRIMARY KEY (client_id, st_name, addr_num, city),
    FOREIGN KEY (client_id) REFERENCES Client(client_id) ON DELETE CASCADE,
    FOREIGN KEY (st_name, addr_num, city)
        REFERENCES Address(st_name, addr_num, city)
);

-- Review 
CREATE TABLE Review (
    hotel_id INT,
    review_id INT,
    message VARCHAR,
    rating INT CHECK (rating BETWEEN 0 AND 10),
    client_id INT NOT NULL,
    PRIMARY KEY (hotel_id, review_id),
    FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id),
    FOREIGN KEY (client_id) REFERENCES Client(client_id)
);

-- Credit Card 
CREATE TABLE CreditCard (
    card_num VARCHAR(30) PRIMARY KEY,
    client_id INT NOT NULL,
    st_name VARCHAR,
    addr_num VARCHAR,
    city VARCHAR,
    FOREIGN KEY (client_id) REFERENCES Client(client_id) ON DELETE CASCADE,
    FOREIGN KEY (st_name, addr_num, city)
        REFERENCES Address(st_name, addr_num, city)
);

-- Booking 
CREATE TABLE Booking (
    book_id INT PRIMARY KEY,
    start_dt DATE,
    end_dt DATE,
    day_price NUMERIC(10,2),
    client_id INT NOT NULL,
    hotel_id INT NOT NULL,
    room_num INT NOT NULL,
    FOREIGN KEY (client_id) REFERENCES Client(client_id),
    FOREIGN KEY (hotel_id, room_num)
        REFERENCES Room(hotel_id, room_num)
);

-- Prevent overlapping bookings
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE Booking
ADD CONSTRAINT no_overlapping_bookings
EXCLUDE USING gist (
    hotel_id WITH =,
    room_num WITH =,
    daterange(start_dt, end_dt, '[]') WITH &&
);