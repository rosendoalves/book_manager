# Book Manager - Sprint 2

Final integrative project. Current sprint: **Sprint 2**, on the `Sprint_2` branch (started from `Sprint_1`).

## Objective

Consolidate the basics of working with relational databases: normalization, secure connections and initial data loading. The application moves its persistence from CSV files to a relational database through the [SQLAlchemy](https://www.sqlalchemy.org/) ORM, and queries an external API for dollar exchange rates.

## Introduction and context

A bookstore that sells to the public needs to modernize its book inventory management system. Because the import costs of books fluctuate, the system must handle prices in different currencies and closely follow the dollar exchange rate to update its values in real time.

Sprint 1 built a Python console application (CLI) to manage the inventory, using the [Cúspide](https://www.cuspide.com/) website as a reference and storing the data in CSV files. Sprint 2 builds on the last Sprint 1 push:

- All the data loaded in the CSV files is migrated to relational tables, generating `.sql` files with the insert statements.
- The repositories read from and write to the database instead of the CSV files.
- Exchange rates are downloaded from [DolarAPI](https://dolarapi.com/v1/dolares).
- New menu options show a bimonetary price list and export prices to CSV.

### Entities

| Entity | Table | Description |
|---|---|---|
| `Book` | `books` | Catalog title: ISBN, title, author, publication year, publisher and genre. |
| `Genre` | `genres` | Literary category a book belongs to. |
| `Publisher` | `publishers` | Supplier or distributor that provides the books to the bookstore. |
| `Currency` | `currencies` | Currency a price is expressed in (ARS, USD, etc.). |
| `ExchangeRateType` | `exchange_rate_types` | Type of dollar exchange rate (Oficial, Blue, MEP, etc.). |
| `Price` | `prices` | Monetary value of a book in a given currency. |
| `Stock` | `stocks` | Available quantity of each book, identified by the book. |
| `DollarRate` | `dollar_rates` | Historical record of exchange rates by type and date. |

## Architecture

```
book_manager/
├── src/book_manager/
│   ├── database/connection.py        # DatabaseConnection and the Transaction context manager
│   ├── entities/entities.py          # Entities with encapsulation and validation
│   ├── models/models.py              # ORM tables with types, keys, constraints and relationships
│   ├── preload_data/preload_data.py  # Preload data (at least 10 per entity)
│   ├── repositories/repositories.py  # Database persistence with full CRUD
│   ├── services/services.py          # Business rules, dollar API and price lists
│   ├── migrations/
│   │   ├── csv/                      # Sprint 1 CSV files (migration source)
│   │   ├── sql/                      # Generated INSERT statements, one file per table
│   │   └── migrations.py             # migrate_data: CSV -> database + .sql files
│   ├── ui/console.py                 # Console menus for every entity
│   └── main.py                       # Entry point: wires the layers and runs the console
├── .env                              # API_URL and DATABASE_URL (no secrets)
├── .env.example                      # Template with every variable
└── requirements.txt
```

Each layer only depends on the one below it: the console uses the services, the services use the repositories, and the repositories turn table rows into entities. Entities keep their validation; models only describe how the data is stored.

Business rules:

- Related records must exist: a book's publisher and genre, a price's book and currency, a stock's book and a rate's type. The database enforces the same rule with foreign keys.
- A record that another record uses cannot be deleted (for example, a publisher with books, or a book with prices or stock).
- ISBNs and currency codes are unique, and a book has at most one price per currency.
- Editing a record modifies the existing object, so every entity that references it sees the change.
- Amounts and quantities are never negative, and a rate's sell value is never below its buy value.

## Database

`DatabaseConnection` picks the database in this order:

1. The URL passed as an argument.
2. The `DATABASE_URL` variable from `.env`. For [Supabase](https://supabase.com/), use the `DIRECT_URL` from **Connect → ORM** and keep the `[YOUR-PASSWORD]` text: it is replaced by `DB_PASSWORD`.
3. A local SQLite file, `src/book_manager/database/book_manager.db`, when `DATABASE_URL` is empty.

The password is read from `DB_PASSWORD`, defined in `.env` (the repository is private) or in `.env.local`, which git ignores and takes precedence.

Every write runs inside a transaction: changes are committed when the block ends and rolled back if an error occurs.

### Migration

`migrate_data(csv_dir, sql_dir)` recreates the tables, loads the CSV files in dependency order and writes one `.sql` file per table with its `INSERT` statements:

```bash
cd src
python -m book_manager.migrations.migrations
```

### Dollar API

The **Cotizaciones del dólar → Obtener cotizaciones por API** option calls `DollarRateService.fetch_rates`, which downloads the rates from `API_URL` and stores them. Each rate is matched to its exchange rate type by the API house (`oficial`, `blue`, etc.); if a rate for that type and date already exists, its values are updated.

## Running

Install the dependencies:

```bash
pip install -r requirements.txt
```

From a local terminal:

```bash
cd src
python -m book_manager.main
```

From Google Colab, after cloning the repository:

```python
%cd /content/book_manager/src
from book_manager.migrations.migrations import (
    DEFAULT_CSV_DIR, DEFAULT_SQL_DIR, migrate_data
)
migrate_data(str(DEFAULT_CSV_DIR), str(DEFAULT_SQL_DIR))  # only for an empty database

from book_manager.main import main
main(import_default_data=False)
```

With `import_default_data=True` (the default), `main` loads the preload CSV files into the database only when it is empty; it never overwrites existing data.

## Reports

All of them are in the **Precios** menu:

- **Lista de precios bimonetaria**: each book in pesos and in the selected currency, converting between pesos and dollars with the latest rate of the chosen type when a price is not loaded.
- **Exportar precios a CSV (todas las monedas)**: one row per book and one column per registered currency, saved to `src/book_manager/exports/prices.csv` by default.
- **Cotizar un libro en pesos**: a book's USD price at the latest rate of the chosen type.

## Preload data

Books, publishers, categories and prices were taken from [Cúspide's 100 best sellers](https://cuspide.com/100-mas-vendidos) on 2026-09-28; book titles, authors and category names are kept as published. Dollar rates were captured the same day from DolarAPI, BNA and Bluelytics, and each exchange rate type names its source in the description. Stock 1/0 represents the availability shown on the site, not exact units.

## Changelog

Changes for each exercise are listed in [CHANGELOG.md](CHANGELOG.md).
