# Python client for barcode lookup, sneaker prices and eBay sold prices

A small Python package for the [Barcodes.gg](https://barcodes.gg) API. It needs Python 3.8 or later and no other package.

- **Barcode lookup:** from a UPC, EAN or GTIN to the sneaker or streetwear item, its style code and its size.
- **Resale prices per size:** StockX, Alias (GOAT), eBay and ten other marketplaces.
- **eBay sold prices:** what any product sold for on 16 eBay sites, with the median, the units sold and the sell-through.
- **Offline functions:** check digit, GTIN validation and GTIN-14 as a database key. They need no account and send no request.

We run the API, and this package is ours. The package is not on PyPI yet, so install it from GitHub:

```sh
pip install git+https://github.com/disable-0001/barcodes-gg-python
```

## Validate a UPC, EAN or GTIN (offline)

```python
from barcodes_gg import check_digit, is_valid, to_gtin14

is_valid("194182854817")        # True
check_digit("400638133393")     # 1
to_gtin14("194182854817")       # '00194182854817'
```

Keep a barcode as text, never as a number. A number loses the zeros at the front of a UPC. In pandas, read the column with `dtype=str`.

## Look up a barcode

Make an account on [barcodes.gg](https://barcodes.gg/pricing) and create an API token. A new account has 250 test calls for 7 days, without a payment method.

```python
import os
from barcodes_gg import Client

client = Client(os.environ["BARCODES_TOKEN"])

item = client.barcode("030888324103")
if item is None:
    print("The API has no product for this barcode.")   # such an answer costs no call
else:
    print(item["product"]["product_name"], item["product"]["product_style_code"], "US", item["barcode"]["product_size"]["us"])
    # Nike Dunk Low Retro White Black Panda DD1391-100 US 7
```

## Prices per size

```python
prices = client.prices("DD1391-100", sites="stockx,alias", currency="EUR")

for site in (prices or {}).get("sites", []):
    for size in site["sizes"]:
        ask = size.get("price") or size.get("ask")   # Alias uses the key "ask"
        print(site["site"], "US", size["us"], ask, site["currency"])
```

`client.prices_by_barcode(code)` returns only the size that the barcode names. This is useful after a scan of a shoe box.

## eBay sold prices

The search works for every product on eBay, not only for sneakers. You need no eBay developer account.

```python
sold = client.sold(q="lego 75192", site="de", condition="new", min_price=400, days=30)

print(sold["summary"]["median"], sold["summary"]["currency"], sold["summary"]["units_sold"], "units sold")
for sale in sold["results"]:
    print(sale["sold_at"], sale["price"], sale["title"])
```

The parameters are in the [documentation of the sold search](https://barcodes.gg/guide/docs/api-instructions/sold-search/).
For a CSV list of items, use the script in [ebay-sold-prices-api](https://github.com/disable-0001/ebay-sold-prices-api).

## Command line

```sh
barcodes-gg check 194182854817        # offline
barcodes-gg lookup 030888324103       # needs BARCODES_TOKEN
barcodes-gg prices DD1391-100
barcodes-gg sold "lego 75192"
```

## Other endpoints and errors

`client.get("/v2/prices/history/DD1391-100", days=90)` calls each GET endpoint of the [OpenAPI file](https://barcodes.gg/openapi.json).

A method returns `None` or an empty list when the API has no result. For every other problem it raises `BarcodesError` with the HTTP `status`:

| Status | Meaning |
|---|---|
| 401, 403 | The token is wrong, or it does not have the ability for this endpoint |
| 422 | A parameter is not valid |
| 429 | Too many requests. Wait for `error.retry_after` seconds |
| 503 | The source did not answer. Try again later |
| 0 | No answer came, for example after a timeout |

## Test

```sh
python test_barcodes_gg.py                        # offline
BARCODES_TOKEN=... python test_barcodes_gg.py     # also calls the API (4 calls)
```

## Other languages

[Ruby](https://github.com/disable-0001/barcodes-gg-ruby), [Go](https://github.com/disable-0001/barcodes-gg-go), [Rust](https://github.com/disable-0001/barcodes-gg-rust), [PHP](https://github.com/disable-0001/barcodes-gg-php), [Dart and Flutter](https://github.com/disable-0001/barcodes-gg-dart), [TypeScript](https://github.com/Murked/barcodes-js-sdk), [MCP server for Claude, ChatGPT and Cursor](https://github.com/disable-0001/barcodes-gg-mcp).

MIT license. The marketplace names belong to their owners. Barcodes.gg is not connected to them.
