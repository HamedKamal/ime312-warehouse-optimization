# SwiftParts warehouse optimization
IME 312 · Operations Research · Group 01

The model chooses which warehouses to open and how much to ship to each customer. It minimizes weekly fixed and shipping costs while meeting demand within warehouse capacities.

## Run the project
From the project directory, run these commands with Python 3 installed.

```sh
python -m pip install -r requirements.txt
python project.py
```

The only input is [group_01.xlsx](data/group_01.xlsx). Each scenario produces an Excel workbook, a text report and a chart in [output](output/group_01_20pct_W1).

## Change the scenarios
Edit the settings at the top of [project.py](project.py) and run it again.

- Set `DEMAND_CHANGE_PERCENT` to `20` for growth, `-20` for a decrease or `0` to skip the demand scenario.
- Set `CLOSED_WAREHOUSES` to `["W1"]` to close W1, or `[]` to skip the closure scenario.

Both scenarios start from the base case. Closing W1 uses the original demand.

## Group 01 results
All three default runs reached an optimal solution. Costs are in USD per week.

| Scenario | Demand | Fixed | Shipping | Total | Change from base |
|---|---:|---:|---:|---:|---:|
| Base | 885 | 18,900 | 7,643 | 26,543 | — |
| Demand +20% | 1,062 | 18,900 | 9,610.40 | 28,510.40 | +1,967.40 |
| W1 closed | 885 | 16,700 | 9,933 | 26,633 | +90 |

Higher demand raises shipping costs while fixed costs stay unchanged. Closing W1 saves $2,200 in fixed costs, but shipping costs rise by $2,290, leaving a net increase of $90 per week.
