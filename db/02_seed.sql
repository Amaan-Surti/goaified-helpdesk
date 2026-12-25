-- Everyone and everything here is made up.
INSERT INTO employees VALUES
    ('E101', 'Meera Nair',    'HR Manager',         'People',      NULL,   true,  '2019-04-01'),
    ('E104', 'Arjun Iyer',    'Engineering Manager','Engineering', NULL,   false, '2020-01-13'),
    ('E105', 'Priya Das',     'IT Manager',         'IT',          NULL,   false, '2020-07-06'),
    ('E102', 'Rohan Mehta',   'Software Engineer',  'Engineering', 'E104', false, '2023-06-19'),
    ('E103', 'Sana Qureshi',  'Support Lead',       'Support',     'E101', false, '2022-02-14'),
    ('E106', 'Kabir Anand',   'Product Designer',   'Engineering', 'E104', false, '2024-09-02'),
    ('E107', 'Leela Joseph',  'IT Engineer',        'IT',          'E105', false, '2021-11-22'),
    ('E108', 'Dev Patil',     'Software Engineer',  'Engineering', 'E104', false, '2026-11-02');

INSERT INTO employee_private VALUES
    ('E101', '9800000101', 'AAAPA0101A', '000111000101', 2400000),
    ('E102', '9800000102', 'AAAPA0102B', '000111000102', 1500000),
    ('E103', '9800000103', 'AAAPA0103C', '000111000103', 1300000),
    ('E104', '9800000104', 'AAAPA0104D', '000111000104', 3200000),
    ('E105', '9800000105', 'AAAPA0105E', '000111000105', 2900000),
    ('E106', '9800000106', 'AAAPA0106F', '000111000106', 1400000),
    ('E107', '9800000107', 'AAAPA0107G', '000111000107', 1200000),
    ('E108', '9800000108', 'AAAPA0108H', '000111000108', 1100000);

INSERT INTO leave_balances VALUES
    ('E101', 'annual', 18, 9),    ('E101', 'sick', 10, 2),   ('E101', 'casual', 6, 3),
    ('E102', 'annual', 18, 11),   ('E102', 'sick', 10, 3),   ('E102', 'casual', 6, 4),
    ('E103', 'annual', 18, 16.5), ('E103', 'sick', 10, 6),   ('E103', 'casual', 6, 6),
    ('E104', 'annual', 18, 5),    ('E104', 'sick', 10, 0),   ('E104', 'casual', 6, 1),
    ('E105', 'annual', 18, 14),   ('E105', 'sick', 10, 1),   ('E105', 'casual', 6, 2),
    ('E106', 'annual', 18, 7.5),  ('E106', 'sick', 10, 4),   ('E106', 'casual', 6, 5),
    ('E107', 'annual', 18, 12),   ('E107', 'sick', 10, 8),   ('E107', 'casual', 6, 0),
    ('E108', 'annual', 1.5, 0),   ('E108', 'sick', 10, 1),   ('E108', 'casual', 6, 0);

INSERT INTO devices VALUES
    ('TW-L-0201', 'E101', 'laptop',  'Dell Latitude 7440',   '2024-05-10', '2027-05-09'),
    ('TW-L-0202', 'E102', 'laptop',  'ThinkPad T14 Gen 4',   '2023-06-19', '2026-06-18'),
    ('TW-M-0310', 'E102', 'monitor', 'Dell P2723DE',         '2023-07-03', '2026-07-02'),
    ('TW-L-0203', 'E103', 'laptop',  'HP EliteBook 840 G10', '2024-02-01', '2027-01-31'),
    ('TW-L-0204', 'E104', 'laptop',  'MacBook Pro 14 M3',    '2024-01-15', '2027-01-14'),
    ('TW-L-0205', 'E105', 'laptop',  'ThinkPad X1 Carbon',   '2022-08-01', '2025-07-31'),
    ('TW-L-0206', 'E106', 'laptop',  'MacBook Pro 14 M3',    '2024-09-02', '2027-09-01'),
    ('TW-L-0207', 'E107', 'laptop',  'ThinkPad T14 Gen 3',   '2022-01-10', '2025-01-09'),
    ('TW-L-0208', 'E108', 'laptop',  'ThinkPad T14 Gen 5',   '2026-11-02', '2029-11-01');

INSERT INTO tickets (employee_id, category, title, description, priority, status, created_at) VALUES
    ('E102', 'IT', 'Monitor flickers', 'The external monitor flickers after an hour of use.', 'normal', 'open', '2026-12-18 11:20+05:30'),
    ('E103', 'HR', 'Insurance card for partner', 'My partner has not received an insurance card yet.', 'normal', 'open', '2026-12-15 16:05+05:30');
