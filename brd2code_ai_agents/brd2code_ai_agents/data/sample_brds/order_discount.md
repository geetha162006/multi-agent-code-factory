# Order Discount Calculator

## Overview
The checkout service needs a function that calculates the discount amount for an order.

## Interface
Module: solution
Function: calculate_discount(order_total: float, customer_tier: str) -> float
Raises: ValueError for invalid inputs.

## Business Rules
1. Discount rate by tier: "standard" 0%, "silver" 5%, "gold" 10%.
2. Orders with order_total of 1000.00 or more receive an additional 5% discount.
3. The total discount rate must not exceed 12%.
4. The returned discount amount is order_total multiplied by the total discount rate, rounded to 2 decimal places (round half up).

## Inputs and Constraints
- order_total must be greater than 0 and at most 100000.00; otherwise raise ValueError.
- customer_tier is case-insensitive; any other value raises ValueError.

## Acceptance Criteria
- calculate_discount(200.00, "gold") returns 20.00
- calculate_discount(1000.00, "silver") returns 100.00
- calculate_discount(1000.00, "gold") returns 120.00 (capped at 12%)
- calculate_discount(0, "gold") raises ValueError
- calculate_discount(50.00, "platinum") raises ValueError
