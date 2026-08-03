-- Seed Data for CommerceCortex

INSERT INTO orders (order_id, customer_id, item, status, location, notes) VALUES
    ('ORD-101', 'CUST-001', 'Gaming Laptop', 'Shipped', 'Berlin Hub', 'Requires signature on delivery'),
    ('ORD-102', 'CUST-001', 'Mechanical Keyboard', 'Processing', 'Warehouse A', 'Out of stock, restocking soon'),
    ('ORD-103', 'CUST-002', '27-inch Monitor', 'Delivered', 'Front Porch', 'Delivered at 2:00 PM'),
    ('ORD-104', 'CUST-002', 'USB-C Hub', 'In Transit', 'Frankfurt Sorting', 'Express shipping'),
    ('ORD-105', 'CUST-003', 'Wireless Mouse', 'Delivered', 'Reception Desk', 'Left with receptionist'),
    ('ORD-106', 'CUST-003', 'Standing Desk', 'Processing', 'Warehouse B', 'Custom configuration pending'),
    ('ORD-107', 'CUST-001', 'Noise-Cancelling Headphones', 'Delivered', 'Mailbox', NULL),
    ('ORD-108', 'CUST-002', 'Webcam HD Pro', 'Cancelled', NULL, 'Cancelled by customer')
ON CONFLICT (order_id) DO NOTHING;

INSERT INTO returns (return_id, order_id, reason, status, escalated, notes) VALUES
    ('RET-001', 'ORD-103', 'Dead pixels on arrival', 'Pending', FALSE, NULL),
    ('RET-002', 'ORD-105', 'Wrong color received', 'Approved', FALSE, 'Replacement shipping'),
    ('RET-003', 'ORD-107', 'Noise cancellation defective after 2 weeks', 'Pending', TRUE, 'Customer requesting full refund')
ON CONFLICT (return_id) DO NOTHING;

INSERT INTO inventory (item_name, sku, stock_qty, warehouse, restock_eta) VALUES
    ('Gaming Laptop', 'SKU-GL-001', 12, 'Warehouse A', NULL),
    ('Mechanical Keyboard', 'SKU-MK-002', 0, 'Warehouse A', '2026-08-01'),
    ('27-inch Monitor', 'SKU-MN-003', 34, 'Warehouse B', NULL),
    ('USB-C Hub', 'SKU-UH-004', 156, 'Warehouse A', NULL),
    ('Wireless Mouse', 'SKU-WM-005', 3, 'Warehouse B', NULL),
    ('Standing Desk', 'SKU-SD-006', 8, 'Warehouse B', NULL)
ON CONFLICT (item_name) DO NOTHING;
