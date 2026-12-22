# Round E source checks

Codex on Beast reviewed these patterns for PR 950. The sources describe the techniques. The CSV rows propose DERPYBase checks and remain gaps.

## Direct facts at hierarchy parents

Hierarchy traversal alone cannot distinguish a manager’s own sales from the branch total. SSAS models direct contributions as data members. See [Microsoft SSAS](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/parent-child-dimension-attributes?view=sql-analysis-services-2025).

## Factless coverage and activity

M1 can subtract sets. Kimball supplies the missing input to that operation, the set of opportunities at the exact grain of the activity. See [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/factless-fact-table/).

## Junk dimension

Kimball groups flags by observed combinations. A wide table retains the flags but supplies no shared profile key. See [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/junk-dimension/).

## Type 4 mini-dimension

A dated star tracks changes to an entity. Kimball’s separate profile key lets different entities reuse a profile while keeping their identities. See [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-4-mini-dimension/).

## Step dimension

An accumulating snapshot records milestones on one process row. Kimball keeps the events individually addressable, including repeated steps. See [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/step-dimension/).

## Audit dimension

CL6 follows one value back to its origin. Kimball makes processing metadata available as dimensions across many facts, so an analyst can count affected rows by load. See [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/audit-dimension/).

## Scoped cell assignments

MDX SCOPE selects cells for assignments. A report filter would remove the unaffected cells that should remain visible. See [Microsoft MDX](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/mdx/managing-scope-and-context-mdx?view=sql-analysis-services-2025).

## Calculated member lifetime

MDX distinguishes query definitions from session definitions. The same name can have different meanings even with identical source facts. See [Microsoft MDX](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/mdx/mdx-calculated-members-building-calculated-members?view=sql-analysis-services-2025).

## Filter policy per metric

M9 changes aggregation grain. MicroStrategy also controls which report predicates reach each metric, a separate decision even at a fixed grain. See [MicroStrategy](https://www2.strategy.com/producthelp/current/ReportDesigner/WebHelp/Lang_1033/Content/level_metrics_filtering.htm).

## Table-based metric transformations

M7 shifts a calendar period. MicroStrategy allows stored associations between sets of keys, including many-to-many mappings that have no fixed offset. See [MicroStrategy](https://www2.strategy.com/producthelp/Current/ProjectDesignGuide/WebHelp/Lang_1033/Content/Expression_based_versus_table_based_transformation.htm).
