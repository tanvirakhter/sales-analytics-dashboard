import os
import pandas as pd
import matplotlib.pyplot as plt


def ensure_dir(path: str) -> None:
    """Create folder if it doesn't exist."""
    os.makedirs(path, exist_ok=True)


def save_kpis(out_dir: str, total_sales: float, total_profit: float, total_orders: int) -> None:
    ensure_dir(out_dir)
    kpi_path = os.path.join(out_dir, "kpi_summary.txt")
    with open(kpi_path, "w", encoding="utf-8") as f:
        f.write("KPI SUMMARY\n")
        f.write("===========\n")
        f.write(f"Total Sales : {total_sales:,.2f}\n")
        f.write(f"Total Profit: {total_profit:,.2f}\n")
        f.write(f"Total Orders: {total_orders:,}\n")


def save_insights(out_dir: str, insights: str) -> None:
    ensure_dir(out_dir)
    insights_path = os.path.join(out_dir, "insights.txt")
    with open(insights_path, "w", encoding="utf-8") as f:
        f.write(insights.strip() + "\n")


def save_plot(out_dir: str, filename: str) -> None:
    ensure_dir(out_dir)
    path = os.path.join(out_dir, filename)
    plt.savefig(path, bbox_inches="tight", dpi=200)
    plt.close()


def main() -> None:
    # -------- Settings --------
    INPUT_FILE = "superstore.csv"   # put this in the same folder as analysis.py
    OUTPUT_DIR = "outputs"          # everything will be saved here

    print("Working directory:", os.getcwd())

    # -------- Load dataset --------
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            f"Could not find '{INPUT_FILE}' in {os.getcwd()}.\n"
            f"Fix: move your file into this folder or update INPUT_FILE with the full path."
        )

    df = pd.read_csv(INPUT_FILE, encoding="latin1")

    # -------- Basic cleaning --------
    # Parse Order Date (Superstore typically uses this exact column name)
    if "Order Date" not in df.columns:
        raise KeyError(
            "Expected a column named 'Order Date'.\n"
            f"Columns found: {list(df.columns)[:15]} ...\n"
            "Fix: check your CSV headers and update the code accordingly."
        )

    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df = df.dropna(subset=["Order Date"])

    # Ensure numeric
    for col in ["Sales", "Profit"]:
        if col not in df.columns:
            raise KeyError(f"Expected a column named '{col}'.")
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["Sales", "Profit"])

    # -------- Save cleaned dataset --------
    ensure_dir(OUTPUT_DIR)
    cleaned_path = os.path.join(OUTPUT_DIR, "cleaned_superstore.csv")
    df.to_csv(cleaned_path, index=False)

    # -------- KPIs --------
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique()) if "Order ID" in df.columns else int(len(df))

    save_kpis(OUTPUT_DIR, total_sales, total_profit, total_orders)

    # -------- Charts --------

    # 1) Sales by Region
    if "Region" in df.columns:
        sales_region = df.groupby("Region")["Sales"].sum().sort_values()
        plt.figure(figsize=(8, 5))
        sales_region.plot(kind="bar")
        plt.title("Sales by Region")
        plt.xlabel("Region")
        plt.ylabel("Sales")
        save_plot(OUTPUT_DIR, "sales_by_region.png")
    else:
        print("Skipping 'Sales by Region' chart: column 'Region' not found.")

    # 2) Profit by Category
    if "Category" in df.columns:
        profit_category = df.groupby("Category")["Profit"].sum().sort_values()
        plt.figure(figsize=(8, 5))
        profit_category.plot(kind="bar")
        plt.title("Profit by Category")
        plt.xlabel("Category")
        plt.ylabel("Profit")
        save_plot(OUTPUT_DIR, "profit_by_category.png")
    else:
        print("Skipping 'Profit by Category' chart: column 'Category' not found.")

    # 3) Monthly Sales Trend
    monthly_sales = df.resample("M", on="Order Date")["Sales"].sum()
    plt.figure(figsize=(9, 5))
    monthly_sales.plot()
    plt.title("Monthly Sales Trend")
    plt.xlabel("Month")
    plt.ylabel("Sales")
    save_plot(OUTPUT_DIR, "monthly_sales_trend.png")

    # -------- Simple auto-insights --------
    # Best region by sales
    best_region_line = ""
    if "Region" in df.columns:
        best_region = df.groupby("Region")["Sales"].sum().sort_values(ascending=False).head(1)
        if len(best_region):
            best_region_line = f"- Top region by sales: {best_region.index[0]} ({best_region.iloc[0]:,.2f})\n"

    # Best category by profit
    best_category_line = ""
    if "Category" in df.columns:
        best_cat = df.groupby("Category")["Profit"].sum().sort_values(ascending=False).head(1)
        if len(best_cat):
            best_category_line = f"- Top category by profit: {best_cat.index[0]} ({best_cat.iloc[0]:,.2f})\n"

    insights = f"""
KEY INSIGHTS
============
- Total sales: {total_sales:,.2f}
- Total profit: {total_profit:,.2f}
- Total orders: {total_orders:,}
{best_region_line}{best_category_line}
- Trend chart saved (monthly sales).
"""

    save_insights(OUTPUT_DIR, insights)

    print("\nSaved outputs ✅")
    print(f"- Cleaned data: {cleaned_path}")
    print(f"- KPI summary : {os.path.join(OUTPUT_DIR, 'kpi_summary.txt')}")
    print(f"- Insights    : {os.path.join(OUTPUT_DIR, 'insights.txt')}")
    print(f"- Charts      : {OUTPUT_DIR}/sales_by_region.png, profit_by_category.png, monthly_sales_trend.png")


if __name__ == "__main__":
    main()
