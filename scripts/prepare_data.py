"""
prepare_data.py
===============
Builds data/sales_fact.csv from the raw UCI "Online Retail II" workbook.

Source : Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
         https://doi.org/10.24432/C5CG6D  -  licensed CC BY 4.0.
Raw file: online_retail_II.xlsx (43.5 MB), download:
         https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip

What this script does
---------------------
1. Reads both yearly sheets (2009-2010 and 2010-2011).
2. Cleans: keeps real sales lines only (positive quantity and price, known
   product description, no postage / manual-adjustment / fee stock codes).
3. Derives three analytics dimensions:
      Market   - United Kingdom / Europe / Rest of World (from Country)
      Category - product category derived from the description with a keyword
                 map (the original dataset has no category column)
      Segment  - New / Returning / Guest customer, judged per invoice
4. Writes two small tables that stay additive under any filter:
      data/sales_fact.csv  - date x market x country x category x segment:
                             revenue, units, line items (the chart grain)
      data/orders.csv      - one row per invoice: date, market, country,
                             segment, customer key, categories bought,
                             revenue, units (the order grain, so order and
                             customer counts are never double counted)

Usage
-----
    pip install pandas openpyxl
    python scripts/prepare_data.py --raw /path/to/online_retail_II.xlsx

Run it from the project root; the CSVs are written to data/.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# 1. Dimension helpers
# --------------------------------------------------------------------------

EUROPE = {
    "EIRE", "Netherlands", "Germany", "France", "Switzerland", "Spain", "Sweden",
    "Denmark", "Belgium", "Portugal", "Italy", "Finland", "Norway", "Austria",
    "Poland", "Greece", "Iceland", "Channel Islands", "Cyprus", "Malta",
    "Lithuania", "Czech Republic", "European Community", "Luxembourg",
}

# Ordered keyword rules. First match wins, so specific product types come
# before the generic decor bucket.
CATEGORY_RULES: list[tuple[str, str]] = [
    ("Candles & Fragrance",
     r"CANDLE|T-?LIGHT|TEALIGHT|INCENSE|FRAGRANCE|POT POURRI|DIFFUSER|SCENT"),
    ("Kitchen & Dining",
     r"MUG|CUP|PLATE|BOWL|JUG|TEAPOT|CUTLERY|SPOON|FORK|KNIFE|CAKE|STAND|TRAY|"
     r"KITCHEN|BOTTLE|GLASS|PANTRY|BAKING|APRON|COFFEE|TEA |NAPKIN|TABLECLOTH|"
     r"PLACEMAT|EGG|JAM|MILK|SUGAR|CAFETIERE|COOK|CHOPPING|GRATER|WHISK|ROLLING|"
     r"POT |PANS|DISH|SAUCE|OIL |VINEGAR|PICNIC|LUNCH|LADLE|CUTTER|BISCUIT|"
     r"BREAD BIN|CHARGER|SIEVE|COLANDER|JUICER|TOASTER|KETTLE|OVEN|BAKE|COASTER|"
     r"PLACE SETTING"),
    ("Bags & Storage",
     r"\bBAG|STORAGE|BASKET|SUITCASE|LUGGAGE|POUCH|\bTIN\b|\bJARS?\b|DRAWER|"
     r"TRUNK|\bBOX|CASE|HOLDALL|RUCKSACK|TROLLEY|HANDBAG|WASHBAG"),
    ("Jewellery & Accessories",
     r"NECKLACE|EARRING|BRACELET|BANGLE|\bRING\b|BROOCH|JEWEL|HAIR|SCARF|GLOVE|"
     r"\bHAT\b|BELT|PURSE|WALLET|UMBRELLA|SUNGLASS|WATCH|BEAD|PENDANT|CHARM|"
     r"SUNHAT|KEYRING|KEY RING"),
    ("Textiles & Soft Furnishing",
     r"TOWEL|BLANKET|THROW|FABRIC|TEXTILE|\bBED\b|PILLOW|CURTAIN|\bRUG\b|QUILT|"
     r"FLANNEL|LINEN|CUSHION|DUVET|SEWING|KNITTING|WOOL|HAMMOCK"),
    ("Stationery & Party",
     r"CARD|PAPER|NOTEBOOK|\bPEN\b|PENCIL|STICKER|WRAP|RIBBON|PARTY|BUNTING|"
     r"BALLOON|ENVELOPE|CHALK|MAGNET|JOURNAL|BOOK|POSTCARD|TAPE|GLITTER|CRAFT|"
     r"PAINT SET|HOLE PUNCH|TISSUE"),
    ("Toys & Games",
     r"\bTOY|GAME|DOLL|PUZZLE|PLAYHOUSE|TEDDY|BABY|RATTLE|SKIPPING|CHILDREN|KIDS|"
     r"JIGSAW|SPACEBOY|FAIRY|HELICOPTER|NINJA|SPACE CADET"),
    ("Garden & Outdoor",
     r"GARDEN|PLANT|FLOWER|\bPOT\b|WATERING|SEED|OUTDOOR|BARBECUE|BBQ|WINDMILL|"
     r"BIRD|\bBEE\b|BUTTERFLY|GREENHOUSE|WHEELBARROW|CAMPING"),
    ("Christmas & Seasonal",
     r"CHRISTMAS|XMAS|ADVENT|SANTA|REINDEER|SNOWMAN|STOCKING|TINSEL|BAUBLE|WREATH|"
     r"GARLAND|NOEL|HOLLY|MISTLETOE|NATIVITY|\bELF\b|SNOWFLAKE|EASTER|HALLOWEEN|"
     r"VALENTINE|SEASONAL|WINTER|SUMMER|ANGEL"),
    ("Home Decor",
     r"HOLDER|FRAME|ORNAMENT|DECORATION|SIGN|CLOCK|MIRROR|LANTERN|DOORMAT|\bMAT\b|"
     r"COVER|HANGING|WALL|PHOTO|DOORSTOP|HOOK|SHELF|HOUSE|LAMPS?|LIGHT|VASE|"
     r"STATUE|FIGURE|PLAQUE|TILE|MOBILE|STOOL|CHAIR|TABLE|DRESSER|FURNITURE|"
     r"SCREEN|CABINET|BENCH|SIDEBOARD|ART|PICTURE|CANVAS"),
]

# Non-product stock codes: postage, discounts, manual entries, fees, samples.
NON_PRODUCT_CODE = re.compile(
    r"^(POST|DOT|M|C2|D|S|B|BANK CHARGES|ADJUST|AMAZONFEE|CRUK|PADS|TEST|"
    r"SP1002|GIFT|DCGS)",
    flags=re.IGNORECASE,
)


def market_of(country: str) -> str:
    if country == "United Kingdom":
        return "United Kingdom"
    if country in EUROPE:
        return "Europe"
    return "Rest of World"


def category_of(description: str) -> str:
    for name, pattern in CATEGORY_RULES:
        if re.search(pattern, description):
            return name
    return "Other"


# --------------------------------------------------------------------------
# 2. Pipeline
# --------------------------------------------------------------------------

def load_raw(raw_path: Path) -> pd.DataFrame:
    if raw_path.suffix == ".pkl":
        df = pd.read_pickle(raw_path)
    else:
        sheets = pd.read_excel(raw_path, sheet_name=None)
        df = pd.concat(sheets.values(), ignore_index=True)
    df.columns = [c.strip().replace(" ", "_") for c in df.columns]
    return df


def build(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["StockCode"] = df["StockCode"].astype(str)
    df["Customer_ID"] = df["Customer_ID"].astype("Float64").astype("Int64")

    # --- clean: real sales lines only -------------------------------------
    df = df.dropna(subset=["Description"])
    df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
    df = df[~df["StockCode"].str.match(NON_PRODUCT_CODE)]
    df = df[df["Invoice"].astype(str).str.upper().str[0] != "C"]  # cancellations

    # --- dimensions -------------------------------------------------------
    # one canonical description per product code keeps the category stable
    canonical = (
        df.groupby("StockCode")["Description"]
        .agg(lambda s: s.value_counts().index[0])
        .str.upper()
    )
    df["Category"] = df["StockCode"].map(canonical).map(category_of)
    df["Market"] = df["Country"].map(market_of)
    df["Date"] = df["InvoiceDate"].dt.normalize()
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.strftime("%Y-%m")

    # --- customer segment (per invoice) -----------------------------------
    known = df.dropna(subset=["Customer_ID"])
    first_purchase = known.groupby("Customer_ID")["Date"].min()
    per_invoice = known.groupby("Invoice").agg(
        customer=("Customer_ID", "first"), invoice_date=("Date", "first")
    )
    is_new = per_invoice["invoice_date"].eq(per_invoice["customer"].map(first_purchase))
    invoice_segment = is_new.map({True: "New", False: "Returning"})
    df["Segment"] = df["Invoice"].map(invoice_segment).fillna("Guest")

    df["Revenue"] = df["Quantity"] * df["Price"]

    # --- aggregate to daily grain -----------------------------------------
    fact = (
        df.groupby(
            ["Date", "Year", "Month", "Market", "Country", "Category", "Segment"],
            as_index=False,
        )
        .agg(
            LineItems=("Revenue", "size"),
            Units=("Quantity", "sum"),
            Revenue=("Revenue", "sum"),
        )
        .sort_values(["Date", "Market", "Category"])
    )
    fact = fact.rename(columns={"LineItems": "line_items"})
    fact = fact.rename(
        columns={
            "Date": "date", "Year": "year", "Month": "month",
            "Market": "market", "Country": "country", "Category": "category",
            "Segment": "segment", "Units": "units", "Revenue": "revenue",
        }
    )

    # --- invoice grain (order header) --------------------------------------
    orders = (
        df.groupby("Invoice")
        .agg(
            date=("Date", "first"),
            market=("Market", "first"),
            country=("Country", "first"),
            segment=("Segment", "first"),
            customer_key=("Customer_ID", "first"),
            categories=("Category", lambda s: "|".join(sorted(set(s)))),
            revenue=("Revenue", "sum"),
            units=("Quantity", "sum"),
        )
        .reset_index()
        .rename(columns={"Invoice": "invoice"})
    )
    orders["customer_key"] = orders["customer_key"].fillna(0).astype("int64")

    for table in (fact, orders):
        table["date"] = pd.to_datetime(table["date"]).dt.strftime("%Y-%m-%d")
        table["revenue"] = table["revenue"].round(2)

    fact = fact[
        ["date", "market", "country", "category", "segment",
         "revenue", "units", "line_items"]
    ].sort_values(["date", "market", "category"])
    orders = orders[
        ["invoice", "date", "market", "country", "segment",
         "customer_key", "categories", "revenue", "units"]
    ].sort_values(["date", "invoice"])
    return fact, orders


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--raw",
        type=Path,
        default=Path("online_retail_II.xlsx"),
        help="path to the downloaded UCI workbook",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data" / "sales_fact.csv",
    )
    args = parser.parse_args()

    raw = load_raw(args.raw)
    fact, orders = build(raw)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fact.to_csv(args.out, index=False)
    orders_out = args.out.parent / "orders.csv"
    orders.to_csv(orders_out, index=False)

    print(f"fact rows   : {len(fact):,}")
    print(f"order rows  : {len(orders):,}")
    print(f"date range  : {fact['date'].min()} -> {fact['date'].max()}")
    print(f"revenue     : {fact['revenue'].sum():,.0f}")
    print(f"written to  : {args.out} ({args.out.stat().st_size/1e6:.2f} MB), "
          f"{orders_out} ({orders_out.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
