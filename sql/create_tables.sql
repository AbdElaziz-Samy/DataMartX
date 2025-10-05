-- create staging tables
CREATE TABLE staging_orders (
  order_id VARCHAR PRIMARY KEY,
  order_date DATE,
  customer_id VARCHAR,
  product_id VARCHAR,
  qty INTEGER,
  unit_price NUMERIC(12,2)
);

CREATE TABLE staging_customers (
  customer_id VARCHAR PRIMARY KEY,
  name TEXT,
  email TEXT,
  address TEXT
);

CREATE TABLE staging_products (
  product_id VARCHAR PRIMARY KEY,
  name TEXT,
  category TEXT,
  brand TEXT
);

-- dim date
CREATE TABLE dim_date (
  date_key INTEGER PRIMARY KEY,
  full_date DATE,
  year INTEGER,
  month INTEGER,
  day INTEGER,
  weekday INTEGER
);

-- dim product
CREATE TABLE dim_product (
  product_key SERIAL PRIMARY KEY,
  product_id VARCHAR UNIQUE,
  name TEXT,
  category TEXT,
  brand TEXT
);

-- dim customer (SCD Type 2)
CREATE TABLE dim_customer (
  customer_key SERIAL PRIMARY KEY,
  customer_id VARCHAR,
  name TEXT,
  email TEXT,
  address TEXT,
  start_date DATE,
  end_date DATE,
  is_current BOOLEAN,
  UNIQUE(customer_id, start_date)
);

-- fact sales
CREATE TABLE fact_sales (
  sale_key BIGSERIAL PRIMARY KEY,
  order_id VARCHAR,
  date_key INTEGER REFERENCES dim_date(date_key),
  product_key INTEGER REFERENCES dim_product(product_key),
  customer_key INTEGER REFERENCES dim_customer(customer_key),
  qty INTEGER,
  unit_price NUMERIC(12,2),
  total_amount NUMERIC(12,2)
);
