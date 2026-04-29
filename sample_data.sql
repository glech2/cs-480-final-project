-- Manager
INSERT INTO Manager (ssn, name, email) VALUES
('111-22-3333', 'Maya Admin', 'manager1@demo.com'),
('222-33-4444', 'Omar Admin', 'manager2@demo.com');

-- Address (Primary Key is st_name, addr_num, city)
INSERT INTO Address (st_name, addr_num, city) VALUES
('Lake Shore Dr', '10', 'Chicago'),
('State St', '200', 'Chicago'),
('5th Ave', '50', 'New York'),
('Beacon St', '12', 'Boston'),
('Elm St', '44', 'Dallas'),
('Pine St', '90', 'Seattle'),
('Michigan Ave', '101', 'Chicago'),
('Congress Ave', '15', 'Austin'),
('Ocean Dr', '33', 'Miami'),
('Colfax Ave', '28', 'Denver');

-- Hotel
INSERT INTO Hotel (hotel_id, name, st_name, addr_num, city) VALUES
(1, 'Chicago Budget Inn', 'Lake Shore Dr', '10', 'Chicago'),
(2, 'Lakeside Hotel', 'State St', '200', 'Chicago'),
(3, 'NY Grand', '5th Ave', '50', 'New York'),
(4, 'Boston Comfort', 'Beacon St', '12', 'Boston');

-- Room
INSERT INTO Room (hotel_id, room_num, num_windw, year_ren, type_access) VALUES
(1, 101, 1, 2012, 'stairs'),
(1, 102, 2, 2018, 'elevator'),
(2, 201, 1, 2019, 'elevator'),
(2, 202, 2, 2020, 'stairs'),
(3, 301, 1, 2017, 'elevator'),
(4, 401, 2, 2016, 'stairs');

-- Client
INSERT INTO Client (client_id, name, email) VALUES
(1, 'Alice Carter', 'alice@example.com'),
(2, 'Brian Hall', 'brian@example.com'),
(3, 'Carla Diaz', 'carla@example.com'),
(4, 'Dev Patel', 'dev@example.com');

-- Client_Address
INSERT INTO Client_Address (client_id, st_name, addr_num, city) VALUES
(1, 'Elm St', '44', 'Dallas'),
(2, 'Pine St', '90', 'Seattle'),
(3, 'Congress Ave', '15', 'Austin'),
(4, 'Michigan Ave', '101', 'Chicago');

-- CreditCard
INSERT INTO CreditCard (card_num, client_id, st_name, addr_num, city) VALUES
('4111111111111111', 1, 'Elm St', '44', 'Dallas'),
('4222222222222222', 2, 'Pine St', '90', 'Seattle'),
('4333333333333333', 3, 'Congress Ave', '15', 'Austin'),
('4444444444444444', 4, 'Michigan Ave', '101', 'Chicago');

-- Booking
INSERT INTO Booking (book_id, start_dt, end_dt, day_price, client_id, hotel_id, room_num) VALUES
(1, '2026-01-10', '2026-01-12', 120.00, 1, 1, 101),
(2, '2026-01-14', '2026-01-16', 120.00, 2, 1, 101),
(3, '2026-02-01', '2026-02-03', 200.00, 1, 3, 301),
(4, '2026-02-10', '2026-02-12', 150.00, 3, 2, 201),
(5, '2026-02-13', '2026-02-15', 160.00, 4, 2, 202),
(6, '2026-03-01', '2026-03-03', 110.00, 2, 4, 401);

-- Review
INSERT INTO Review (hotel_id, review_id, message, rating, client_id) VALUES
(1, 1, 'Very noisy and not clean.', 1, 1),
(1, 2, 'Bad overall experience.', 1, 2),
(2, 1, 'Decent stay.', 7, 3),
(3, 1, 'Great hotel.', 9, 1);