-- Example test data for the provided schema.
-- Load after running your schema script.

INSERT INTO Manager (ssn, name, email) VALUES
('111-22-3333', 'Maya Admin', 'manager1@demo.com'),
('222-33-4444', 'Omar Admin', 'manager2@demo.com');

INSERT INTO Address (address_id, city, st_name, addr_num) VALUES
(1, 'Chicago', 'Lake Shore Dr', '10'),
(2, 'Chicago', 'State St', '200'),
(3, 'New York', '5th Ave', '50'),
(4, 'Boston', 'Beacon St', '12'),
(5, 'Dallas', 'Elm St', '44'),
(6, 'Seattle', 'Pine St', '90'),
(7, 'Chicago', 'Michigan Ave', '101'),
(8, 'Austin', 'Congress Ave', '15'),
(9, 'Miami', 'Ocean Dr', '33'),
(10, 'Denver', 'Colfax Ave', '28');

INSERT INTO Hotel (hotel_id, name, address_id) VALUES
(1, 'Chicago Budget Inn', 1),
(2, 'Lakeside Hotel', 2),
(3, 'NY Grand', 3),
(4, 'Boston Comfort', 4);

INSERT INTO Room (hotel_id, room_num, num_windw, year_ren, type_access) VALUES
(1, 101, 1, 2012, 'stairs'),
(1, 102, 2, 2018, 'elevator'),
(2, 201, 1, 2019, 'elevator'),
(2, 202, 2, 2020, 'stairs'),
(3, 301, 1, 2017, 'elevator'),
(4, 401, 2, 2016, 'stairs');

INSERT INTO Client (client_id, name, email) VALUES
(1, 'Alice Carter', 'alice@example.com'),
(2, 'Brian Hall', 'brian@example.com'),
(3, 'Carla Diaz', 'carla@example.com'),
(4, 'Dev Patel', 'dev@example.com');

INSERT INTO Client_Address (client_id, address_id) VALUES
(1, 5),   -- Dallas
(2, 6),   -- Seattle
(3, 8),   -- Austin
(4, 7);   -- Chicago

INSERT INTO CreditCard (card_num, client_id, billing_address_id) VALUES
('4111111111111111', 1, 5),
('4222222222222222', 2, 6),
('4333333333333333', 3, 8),
('4444444444444444', 4, 7);

INSERT INTO Booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num) VALUES
(1, '2026-01-10', '2026-01-12', 120.00, 1, 1, 101),
(2, '2026-01-14', '2026-01-16', 120.00, 2, 1, 101),
(3, '2026-02-01', '2026-02-03', 200.00, 1, 3, 301),
(4, '2026-02-10', '2026-02-12', 150.00, 3, 2, 201),
(5, '2026-02-13', '2026-02-15', 160.00, 4, 2, 202),
(6, '2026-03-01', '2026-03-03', 110.00, 2, 4, 401);

INSERT INTO Review (hotel_id, review_id, message, rating, client_id) VALUES
(1, 1, 'Very noisy and not clean.', 1, 1),
(1, 2, 'Bad overall experience.', 1, 2),
(2, 1, 'Decent stay.', 7, 3),
(3, 1, 'Great hotel.', 9, 1);
