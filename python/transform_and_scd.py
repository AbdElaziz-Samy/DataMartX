# transform_and_scd.py
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import date

# تعديل URI حسب بيئتك
ENGINE_URI = 'postgresql://postgres:postgres@localhost:5432/dwh'
engine = create_engine(ENGINE_URI)

# تحميل بيانات staging من CSV (كمثال)
stg_orders = pd.read_csv('data/sample_orders.csv', parse_dates=['order_date'])
stg_customers = pd.read_csv('data/sample_customers.csv')
stg_products = pd.read_csv('data/sample_products.csv')

# 1) ملء dim_date
def load_dim_date(df_orders):
    df = df_orders.copy()
    df['date_key'] = df['order_date'].dt.strftime('%Y%m%d').astype(int)
    dates = df[['order_date','date_key']].drop_duplicates()
    dates['full_date'] = dates['order_date']
    dates['year'] = dates['order_date'].dt.year
    dates['month'] = dates['order_date'].dt.month
    dates['day'] = dates['order_date'].dt.day
    dates['weekday'] = dates['order_date'].dt.weekday
    dates = dates[['date_key','full_date','year','month','day','weekday']]
    dates.to_sql('dim_date', engine, if_exists='append', index=False)

# 2) upsert dim_product (simple upsert: insert if not exists)
def upsert_dim_product(df_products):
    with engine.begin() as conn:
        for _, r in df_products.iterrows():
            sql = text("""
            INSERT INTO dim_product (product_id,name,category,brand)
            VALUES (:product_id,:name,:category,:brand)
            ON CONFLICT (product_id) DO UPDATE
              SET name = EXCLUDED.name,
                  category = EXCLUDED.category,
                  brand = EXCLUDED.brand;
            """)
            conn.execute(sql, **r.to_dict())

# 3) SCD Type 2 for dim_customer
def scd_type2_customers(df_customers):
    with engine.begin() as conn:
        for _, row in df_customers.iterrows():
            cid = row['customer_id']
            # fetch current record
            cur = conn.execute(text("SELECT customer_key,name,email,address FROM dim_customer WHERE customer_id=:cid AND is_current=TRUE"), {'cid':cid}).fetchone()
            if cur is None:
                # insert new
                conn.execute(text("INSERT INTO dim_customer (customer_id,name,email,address,start_date,is_current) VALUES (:cid,:name,:email,:address, CURRENT_DATE, TRUE)"), 
                             {'cid':cid,'name':row['name'],'email':row['email'],'address':row['address']})
            else:
                # compare
                if (cur['name'] != row['name']) or (cur['email'] != row['email']) or (cur['address'] != row['address']):
                    # expire current
                    conn.execute(text("UPDATE dim_customer SET is_current=FALSE, end_date = CURRENT_DATE WHERE customer_key = :ck"), {'ck': cur['customer_key']})
                    # insert new
                    conn.execute(text("INSERT INTO dim_customer (customer_id,name,email,address,start_date,is_current) VALUES (:cid,:name,:email,:address, CURRENT_DATE, TRUE)"), 
                                 {'cid':cid,'name':row['name'],'email':row['email'],'address':row['address']})

# 4) load fact_sales linking keys
def load_fact_sales(df_orders):
    # compute total
    df = df_orders.copy()
    df['total_amount'] = df['qty'] * df['unit_price']
    df['date_key'] = df['order_date'].dt.strftime('%Y%m%d').astype(int)

    # map product_key and customer_key by joining to dim tables
    dim_p = pd.read_sql('SELECT product_key,product_id FROM dim_product', engine)
    dim_c = pd.read_sql("SELECT customer_key,customer_id FROM dim_customer WHERE is_current=TRUE", engine)

    df = df.merge(dim_p, how='left', left_on='product_id', right_on='product_id')
    df = df.merge(dim_c, how='left', left_on='customer_id', right_on='customer_id')

    fact = df[['order_id','date_key','product_key','customer_key','qty','unit_price','total_amount']]
    fact.to_sql('fact_sales', engine, if_exists='append', index=False)

if __name__ == '__main__':
    load_dim_date(stg_orders)
    upsert_dim_product(stg_products)
    scd_type2_customers(stg_customers)
    load_fact_sales(stg_orders)
    print('Done')
