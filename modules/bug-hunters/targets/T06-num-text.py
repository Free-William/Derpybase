def _num_text(v):
    """A scale as every writer prints it: 12000, 2.5, 0.00001; never 1e-05, which the formula, DAX and Tableau
    readers don't take (PR130-R2-AG-03, Antigravity)."""
    if float(v).is_integer():
        return str(int(v))
    return ("%.15f" % v).rstrip("0").rstrip(".")

