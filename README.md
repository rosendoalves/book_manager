# Book Manager - Sprint 1

Final integrative project. Current sprint: **Sprint 1**, on the `Sprint_1` branch.

## Objective

Apply the knowledge acquired in object-oriented programming and in storing data in files for persistence.

## Introduction and context

A bookstore that sells to the public needs to modernize its book inventory management system. Because the import costs of books fluctuate, the system must handle prices in different currencies and closely follow the dollar exchange rate to update its values in real time.

This sprint builds a Python console application (CLI) to manage the bookstore's inventory, using the [Cúspide](https://www.cuspide.com/) website as a reference. Quoting books according to the dollar rate and comparing prices with online competitors are part of the system's overall goal.

### Entities

| Entity | Description |
|---|---|
| `Book` | Catalog title: ISBN, title, author, publication year, publisher and genre. |
| `Genre` | Literary category a book belongs to. |
| `Publisher` | Supplier or distributor that provides the books to the bookstore. |
| `Currency` | Currency a price is expressed in (ARS, USD, etc.). |
| `ExchangeRateType` | Type of dollar exchange rate (Oficial, Blue, MEP, etc.). |
| `Price` | Monetary value of a book in a given currency. |
| `Stock` | Available quantity of each book, identified by the book. |
| `DollarRate` | Historical record of exchange rates by type and date. |

## Architecture

```
src/book_manager/
├── entities/entities.py          # Entities with encapsulation and validation
├── repositories/repositories.py  # CSV persistence with full CRUD
├── services/services.py          # Business rules on top of the repositories
├── preload_data/preload_data.py  # Preload data (at least 10 per entity)
├── migrations/csv/               # CSV files with the persisted data
├── ui/console.py                 # Console menus for every entity
└── main.py                       # Entry point: wires the layers and runs the console
```

Each layer only depends on the one below it: the console uses the services, the services use the repositories, and the repositories build the entities from the CSV files. Relationships are stored in the CSV files by ID and turned back into object references when loaded.

Business rules enforced by the services:

- A record that another record uses cannot be deleted (for example, a publisher with books, or a book with prices or stock).
- ISBNs and currency codes are unique, and a book has at most one price per currency.
- Editing a record modifies the existing object, so every entity that references it sees the change.
- A book's USD price can be quoted in pesos with the latest rate of any exchange rate type.
- Stock supports adding and removing units; it can never go below zero.

## Running

The project has no external dependencies; the Python standard library is enough.

From Google Colab:

```python
%cd /content/book_manager/src
from book_manager.main import main
main(import_default_data=False)
```

From a local terminal:

```bash
cd src
python -m book_manager.main
```

With `import_default_data=True` (the default), `main` creates any missing preload CSV file in `migrations/csv`. It never overwrites existing files.

## Preload data

Books, publishers, categories and prices were taken from [Cúspide's 100 best sellers](https://cuspide.com/100-mas-vendidos) on 2026-09-28; book titles, authors and category names are kept as published. Dollar rates were captured the same day from DolarAPI, BNA and Bluelytics, and each exchange rate type names its source in the description. Stock 1/0 represents the availability shown on the site, not exact units.

## Changelog

Changes for each exercise are listed in [CHANGELOG.md](CHANGELOG.md).
