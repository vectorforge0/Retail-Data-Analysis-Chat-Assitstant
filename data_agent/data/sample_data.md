# BigQuery Dataset Sample Data

This file contains the top 5 rows for all required tables in the `bigquery-public-data.thelook_ecommerce` dataset.

## Table: `orders`

|   order_id |   user_id | status    | gender   | created_at                | returned_at   | shipped_at   | delivered_at   |   num_of_item |
|-----------:|----------:|:----------|:---------|:--------------------------|:--------------|:-------------|:---------------|--------------:|
|         12 |         9 | Cancelled | F        | 2025-02-26 07:18:59+00:00 | NaT           | NaT          | NaT            |             1 |
|         22 |        16 | Cancelled | F        | 2024-05-23 00:18:20+00:00 | NaT           | NaT          | NaT            |             2 |
|         28 |        21 | Cancelled | F        | 2026-04-02 09:34:32+00:00 | NaT           | NaT          | NaT            |             1 |
|         34 |        28 | Cancelled | F        | 2025-07-19 06:00:11+00:00 | NaT           | NaT          | NaT            |             3 |
|         73 |        65 | Cancelled | F        | 2024-05-06 22:20:39+00:00 | NaT           | NaT          | NaT            |             4 |

## Table: `order_items`

|     id |   order_id |   user_id |   product_id |   inventory_item_id | status     | created_at                | shipped_at                | delivered_at              | returned_at   |   sale_price |
|-------:|-----------:|----------:|-------------:|--------------------:|:-----------|:--------------------------|:--------------------------|:--------------------------|:--------------|-------------:|
| 161363 |     111344 |     88820 |        14235 |              435734 | Cancelled  | 2025-04-12 05:11:49+00:00 | NaT                       | NaT                       | NaT           |         0.02 |
|  38751 |      26699 |     21341 |        14235 |              104536 | Complete   | 2026-05-08 07:01:44+00:00 | 2026-05-07 08:35:28+00:00 | 2026-05-11 23:31:28+00:00 | NaT           |         0.02 |
|  52902 |      36439 |     29102 |        14235 |              142877 | Complete   | 2020-11-26 20:48:37+00:00 | 2020-11-28 18:52:25+00:00 | 2020-11-28 21:29:25+00:00 | NaT           |         0.02 |
| 151418 |     104409 |     83369 |        14235 |              409085 | Processing | 2024-12-05 20:55:00+00:00 | NaT                       | NaT                       | NaT           |         0.02 |
|  24534 |      16970 |     13546 |        14235 |               66172 | Shipped    | 2026-05-15 00:20:20+00:00 | 2026-05-15 10:18:32+00:00 | NaT                       | NaT           |         0.02 |

## Table: `products`

|    id |    cost | category    | name                                                    | brand   |   retail_price | department   | sku                              |   distribution_center_id |
|------:|--------:|:------------|:--------------------------------------------------------|:--------|---------------:|:-------------|:---------------------------------|-------------------------:|
| 13842 | 2.51875 | Accessories | Low Profile Dyed Cotton Twill Cap - Navy W39S55D        | MG      |           6.25 | Women        | EBD58B8A3F1D72F4206201DA62FB1204 |                        1 |
| 13928 | 2.33835 | Accessories | Low Profile Dyed Cotton Twill Cap - Putty W39S55D       | MG      |           5.95 | Women        | 2EAC42424D12436BDD6A5B8A88480CC3 |                        1 |
| 14115 | 4.87956 | Accessories | Enzyme Regular Solid Army Caps-Black W35S45D            | MG      |          10.99 | Women        | EE364229B2791D1EF9355708EFF0BA34 |                        1 |
| 14157 | 4.64877 | Accessories | Enzyme Regular Solid Army Caps-Olive W35S45D (One Size) | MG      |          10.99 | Women        | 00BD13095D06C20B11A2993CA419D16B |                        1 |
| 14273 | 6.50793 | Accessories | Washed Canvas Ivy Cap - Black W11S64C                   | MG      |          15.99 | Women        | F531DC20FDE20B7ADF3A73F52B71D0AF |                        1 |

## Table: `users`

|    id | first_name   | last_name   | email                      |   age | gender   | state   | street_address                | postal_code   | city   | country   |   latitude |   longitude | traffic_source   | created_at                | user_geom                        |
|------:|:-------------|:------------|:---------------------------|------:|:---------|:--------|:------------------------------|:--------------|:-------|:----------|-----------:|------------:|:-----------------|:--------------------------|:---------------------------------|
| 22164 | Bob          | Olson       | bobolson@example.com       |    58 | M        | Acre    | 71054 Phillips Crescent       | 69980-000     | null   | Brasil    |   -8.06535 |    -72.8709 | Search           | 2022-05-06 04:49:00+00:00 | POINT(-72.87094866 -8.065346116) |
| 51426 | Bobby        | Mccormick   | bobbymccormick@example.org |    36 | M        | Acre    | 99245 Martin Forks Suite 935  | 69980-000     | null   | Brasil    |   -8.06535 |    -72.8709 | Search           | 2025-12-17 03:49:00+00:00 | POINT(-72.87094866 -8.065346116) |
|  8071 | Jacqueline   | Lee         | jacquelinelee@example.com  |    37 | F        | Acre    | 41019 Tucker Divide Suite 116 | 69980-000     | null   | Brasil    |   -8.06535 |    -72.8709 | Search           | 2026-05-30 09:15:00+00:00 | POINT(-72.87094866 -8.065346116) |
| 44242 | Douglas      | Murphy      | douglasmurphy@example.com  |    70 | M        | Acre    | 396 Lindsay Spring Suite 426  | 69980-000     | null   | Brasil    |   -8.06535 |    -72.8709 | Search           | 2020-03-31 04:07:00+00:00 | POINT(-72.87094866 -8.065346116) |
| 29282 | Dana         | Patton      | danapatton@example.com     |    32 | F        | Acre    | 68123 Gibson Lakes            | 69980-000     | null   | Brasil    |   -8.06535 |    -72.8709 | Search           | 2023-07-30 10:18:00+00:00 | POINT(-72.87094866 -8.065346116) |

