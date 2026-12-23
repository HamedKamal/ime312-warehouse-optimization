# IME 312 - Group 01 - SwiftParts
INPUT_FILE = "group_01.xlsx"
DEMAND_CHANGE_PERCENT = 20   # 20 for growth, -20 for a decrease, 0 to skip
CLOSED_WAREHOUSES = ["W1"]   # [] to skip, or ["W1", "W2"] to close both

import sys
from pathlib import Path
import pandas as pd
import pulp
import matplotlib.pyplot as plt


# 1. Read one workbook and run the selected cases
def main():
    folder = Path(__file__).parent
    path = folder / "data" / INPUT_FILE
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])

    sheets = pd.read_excel(path, sheet_name=None)
    percent = DEMAND_CHANGE_PERCENT
    closed = CLOSED_WAREHOUSES
    label = "_".join(closed)
    output = folder / "output" / f"{path.stem}_{percent}pct_{label}"
    output.mkdir(parents=True, exist_ok=True)
    print("Results:", output)

    solve_case(sheets, 0, [], output, "base")

    if percent < -100:
        print("Demand cannot decrease by more than 100%.")
    elif percent != 0:
        solve_case(sheets, percent, [], output, f"demand_{percent}pct")

    available = sheets["Warehouses"]["warehouse"].tolist()
    unknown = set(closed) - set(available)  # Selected names missing from Excel
    if unknown:
        print("Unknown warehouse. Choose from:", available)
    elif closed:
        solve_case(sheets, 0, closed, output, "closed_" + label)


# 2. Build and solve one case
def solve_case(sheets, percent, closed, output, name):
    warehouses = sheets["Warehouses"].set_index("warehouse")
    customers = sheets["Customers"].set_index("customer")
    rates = sheets["ShippingCost"].set_index("warehouse")
    rates = rates.loc[warehouses.index, customers.index]
    settings = sheets["Settings"].set_index("parameter")
    demand = customers["demand"] * (1 + percent / 100)
    capacity = warehouses["capacity"].copy()
    capacity.loc[closed] = 0

    model = pulp.LpProblem("SwiftParts", pulp.LpMinimize)
    routes = rates.stack().index.tolist()  # One (warehouse, customer) pair per rate
    is_open = pulp.LpVariable.dicts("open", warehouses.index.tolist(), cat="Binary")
    shipment = pulp.LpVariable.dicts("ship", routes, lowBound=0, cat="Continuous")

    sent = {}       # Total units leaving each warehouse
    received = {}   # Total units reaching each customer
    fixed_cost = 0
    for warehouse in warehouses.index:
        sent[warehouse] = 0
        fixed_cost = fixed_cost + warehouses.at[warehouse, "fixed_cost"] * is_open[warehouse]
    for customer in customers.index:
        received[customer] = 0

    shipping_cost = 0
    for warehouse, customer in routes:
        units = shipment[warehouse, customer]
        sent[warehouse] = sent[warehouse] + units
        received[customer] = received[customer] + units
        shipping_cost = shipping_cost + rates.at[warehouse, customer] * units

    model += fixed_cost + shipping_cost
    for customer in customers.index:
        model += received[customer] == demand[customer]
    for warehouse in warehouses.index:
        model += sent[warehouse] <= capacity[warehouse] * is_open[warehouse]
    model += pulp.lpSum(is_open.values()) <= settings.at["max_open", "value"]
    for warehouse in closed:
        model += is_open[warehouse] == 0
    for pair in sheets["Conflicts"].itertuples():
        model += is_open[pair.warehouse_a] + is_open[pair.warehouse_b] <= 1
    for rule in sheets["Dependencies"].itertuples():
        model += is_open[rule.warehouse] <= is_open[rule.requires]

    model.solve(pulp.PULP_CBC_CMD(msg=False))
    status = pulp.LpStatus[model.status]
    if status != "Optimal":
        failure = pd.DataFrame({"Status": [status], "Message": ["No optimal solution."]})
        save_reports(output, name, {"Summary": failure})
        return

    # 3. Prepare the three result tables
    summary = pd.DataFrame({
        "Item": ["Case", "Status", "Total cost", "Fixed cost", "Shipping cost", "Total demand"],
        "Value": [name, status, pulp.value(model.objective), pulp.value(fixed_cost),
                  pulp.value(shipping_cost), round(demand.sum(), 8)]
    })
    usage = []  # One row per warehouse
    for warehouse in warehouses.index:
        state = warehouse_status(is_open[warehouse].value())
        shipped = pulp.value(sent[warehouse])
        usage.append([warehouse, state, capacity[warehouse], shipped])
    usage = pd.DataFrame(usage, columns=["Warehouse", "Status", "Capacity", "Shipped"])
    usage["Utilization %"] = (100 * usage["Shipped"] / usage["Capacity"]).round(2)

    deliveries = []  # One row per route
    for warehouse, customer in routes:
        units = shipment[warehouse, customer].value()
        rate = rates.at[warehouse, customer]
        deliveries.append([warehouse, customer, units, rate, units * rate])
    plan = pd.DataFrame(deliveries, columns=["From", "To", "Units", "Unit USD", "Cost USD"])
    plan = plan[plan["Units"] > 0.000001]
    save_reports(output, name, {"Summary": summary, "Warehouses": usage, "Shipping Plan": plan})

    # 4. Bonus chart (Tutorial 6.4)
    fig, ax = plt.subplots()
    ax.bar(usage["Warehouse"], usage["Capacity"], color="#B7CEE3", label="Capacity")
    ax.bar(usage["Warehouse"], usage["Shipped"], width=0.5, color="#00776D", label="Shipped")
    ax.set_ylabel("Units per week")
    ax.set_title("SwiftParts - " + name)
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    fig.tight_layout()
    fig.savefig(output / f"{name}_chart.png", dpi=120)
    plt.close(fig)


def warehouse_status(value):
    if value > 0.5:
        return "Open"
    return "Closed"


def save_reports(output, name, tables):
    report = f"SwiftParts - {name} (USD per week)\n"
    writer = pd.ExcelWriter(output / f"{name}_results.xlsx", engine="openpyxl")
    for title, table in tables.items():
        report = report + "\n" + title + "\n" + table.to_string(index=False, na_rep="N/A") + "\n"
        table.to_excel(writer, sheet_name=title, index=False, na_rep="N/A")
        writer.sheets[title].sheet_format.defaultColWidth = 22
    writer.close()
    print(report)
    text_file = output / f"{name}_report.txt"
    text_file.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
