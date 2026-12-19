"""Builds data/projects.db: a small SAMPLE internal database (fictional data) used by the db_query tool."""
import sqlite3, pathlib
p = pathlib.Path(__file__).with_name("projects.db")
p.unlink(missing_ok=True)
db = sqlite3.connect(p)
db.executescript("""
CREATE TABLE projects (
  id INTEGER PRIMARY KEY, client TEXT, technology TEXT, country TEXT,
  capacity_kw REAL, installed_cost_usd REAL, year INTEGER, annual_savings_usd REAL);
INSERT INTO projects VALUES
 (1,'Maple Dental','solar','Canada',60,72000,2025,9800),
 (2,'Riverside Hotel','solar','USA',250,287500,2026,41000),
 (3,'Oakline Logistics','battery','USA',500,410000,2026,58000),
 (4,'Hartley School','heat_pump','UK',120,168000,2025,21000),
 (5,'Northwind Supply','solar','USA',400,436000,2026,66000),
 (6,'Northwind Supply','battery','USA',300,255000,2026,37000),
 (7,'Bayview Clinic','heat_pump','Canada',45,61000,2026,7400),
 (8,'Cedar Apartments','heat_pump','UK',300,402000,2026,52000),
 (9,'Summit Foods','solar','Canada',180,212000,2026,27500),
 (10,'Summit Foods','battery','Canada',200,176000,2026,24000);
""")
db.commit(); print("built", p)
