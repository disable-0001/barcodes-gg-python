"""python test_barcodes_gg.py     offline. With BARCODES_TOKEN it also calls the API (4 calls)."""
import os

from barcodes_gg import BarcodesError, Client, check_digit, is_valid, to_gtin14

assert check_digit("400638133393") == 1 and check_digit("12x") is None and check_digit("") is None
assert is_valid("194182854817")
for bad in ("194182854818", "194182854817\n", "12345", "", "１９４１８２８５４８１７"):
    assert not is_valid(bad), bad
assert to_gtin14("194182854817") == to_gtin14("0194182854817") == "00194182854817" and to_gtin14("1") is None

token = os.environ.get("BARCODES_TOKEN")
if token:
    client = Client(token)
    item = client.barcode("030888324103")
    assert item["product"]["product_style_code"] == "DD1391-100" and item["barcode"]["product_size"]["us"] == "7"
    assert client.barcode("000000000000") is None
    assert client.style_code("DD1391-100")
    assert client.prices_by_barcode("030888324103", fresh="cache")["sites"]
    assert client.sold(q="lego 75192", condition="new", count=10)["summary"]["median"] > 0
    try:
        Client("wrong").barcode("030888324103")
        raise AssertionError("a wrong token must raise")
    except BarcodesError as e:
        assert e.status == 401
    print("api ok")
print("ok")
