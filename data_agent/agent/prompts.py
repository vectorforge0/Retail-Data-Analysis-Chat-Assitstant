DB_SCHEMA = """
Table: `bigquery-public-data.thelook_ecommerce.users`
Columns: id (INTEGER), first_name (STRING), last_name (STRING), email (STRING), age (INTEGER), gender (STRING), state (STRING), street_address (STRING), postal_code (STRING), city (STRING), country (STRING), latitude (FLOAT), longitude (FLOAT), traffic_source (STRING), created_at (TIMESTAMP)

Table: `bigquery-public-data.thelook_ecommerce.products`
Columns: id (INTEGER), cost (FLOAT), category (STRING), name (STRING), brand (STRING), retail_price (FLOAT), department (STRING), sku (STRING), distribution_center_id (INTEGER)

Table: `bigquery-public-data.thelook_ecommerce.order_items`
Columns: id (INTEGER), order_id (INTEGER), user_id (INTEGER), product_id (INTEGER), inventory_item_id (INTEGER), status (STRING), created_at (TIMESTAMP), shipped_at (TIMESTAMP), delivered_at (TIMESTAMP), returned_at (TIMESTAMP), sale_price (FLOAT)
Note: For completed sales, ensure status NOT IN ('Cancelled', 'Returned').
"""

