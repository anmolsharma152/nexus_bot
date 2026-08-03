-- CommerceCortex Database Schema

CREATE TABLE IF NOT EXISTS orders (
    order_id    VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    item        VARCHAR(100) NOT NULL,
    status      VARCHAR(30) NOT NULL CHECK (status IN ('Processing', 'Shipped', 'In Transit', 'Delivered', 'Cancelled')),
    location    VARCHAR(100),
    notes       TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS returns (
    return_id   VARCHAR(20) PRIMARY KEY,
    order_id    VARCHAR(20) NOT NULL REFERENCES orders(order_id),
    reason      VARCHAR(200) NOT NULL,
    status      VARCHAR(30) NOT NULL CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Completed')),
    escalated   BOOLEAN DEFAULT FALSE,
    notes       TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS inventory (
    item_name   VARCHAR(100) PRIMARY KEY,
    sku         VARCHAR(30) UNIQUE NOT NULL,
    stock_qty   INTEGER NOT NULL DEFAULT 0,
    warehouse   VARCHAR(50),
    restock_eta VARCHAR(50)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_returns_order_id ON returns(order_id);
CREATE INDEX IF NOT EXISTS idx_returns_status ON returns(status);
