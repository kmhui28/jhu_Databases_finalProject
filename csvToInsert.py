"""
This file is used to converts the csv data from the F1 files into one line insert statements. 
"""
import csv
import os
import re

#Link to directory that contains all the downloaded csv files
DATA_DIR = "data"
OUT_FILE = "f1_insertStatements.sql"

# Order carefully by who utilized foreign keys vs. where the primary key originates from
ORDER = [
    "seasons", "circuits", "constructors", "drivers", "status",
    "races",
    "results", "sprint_results", "qualifying", "lap_times", "pit_stops",
    "driver_standings", "constructor_standings", "constructor_results",
]

# cap laptimes if too many rows
MAX_ROWS = {"lap_times": 5000}

# Skip columns that have not been added to our query
SKIP_COLUMNS = {
    "races": {"fp1_date", "fp1_time", "fp2_date", "fp2_time", "fp3_date",
              "fp3_time", "quali_date", "quali_time", "sprint_date", "sprint_time"},
}

# Track numbers
NUMBER = re.compile(r"^-?(0|[1-9]\d*)(\.\d+)?$")


def sql_value(v):
    if v == "\\N" or v == "":
        return "NULL"
    if NUMBER.match(v):
        return v
    v = v.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{v}'"

#Write to the out file
with open(OUT_FILE, "w", encoding="utf-8") as out:
    out.write("SET FOREIGN_KEY_CHECKS = 0;\nSET autocommit = 0;\n\n")
    for table in ORDER:
        fname = f"data/{table}.csv"

        #Open the file
        with open(fname, newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            skip = SKIP_COLUMNS.get(table, set())
            keep = [i for i, h in enumerate(header) if h not in skip]

            limit = MAX_ROWS.get(table)
            count = 0
            out.write(f"-- {table}\n")
            
            #Read each row in and create an associated insert statement
            for row in reader:
                if limit is not None and count >= limit:
                    break
                vals = ", ".join(sql_value(row[i]) for i in keep)
                out.write(f"insert into {table} values ( {vals} );\n")
                count += 1
            out.write("COMMIT;\n\n")
            print(f"{table}: {count} rows")

    out.write("SET FOREIGN_KEY_CHECKS = 1;\n")

print(f"Done -> {OUT_FILE}")
