# Kitchen quantities

Run `python3 modules/derpish/test_b35_kitchen.py` from the repository root. These proposed programs use existing words on synthetic rows in **business/whole amount**.

Give **count all** a nonempty recipe in `needs` and ingredient stock in `given`. Both are maps keyed by the same ingredient names. Each recipe amount is a positive whole number of grams per batch. Stock must be a nonnegative whole number of grams. For example, 300 g of flour and 5 g of salt allow three batches needing 100 g of flour and 1 g of salt each.

**enough left** checks a nonnegative whole batch count in `size` against that same answer. Zero stock is known. Missing, blank or noninteger stock holds with “stock unknown”, even when another ingredient already rules out the order. A fractional recipe amount also holds. No gram input is rounded to make it pass.

Use **whole amount** only for an explicit conversion from signed whole milligrams. The program rounds to the nearest 1,000 mg using the half-away-from-zero rule in `rows/rounding.csv`, divides by 1,000, then returns the integral gram value. For example, 499 mg gives 0 g, 500 mg gives 1 g and −500 mg gives −1 g. The conversion accepts signed adjustments. Stock itself cannot be negative.

Stock and the magnitude of the conversion input are limited to 2^52 − 1 in their respective units to keep division within a conservative precision range. The tests check 1,000 exact fills and both one-gram neighbors against integer arithmetic.
