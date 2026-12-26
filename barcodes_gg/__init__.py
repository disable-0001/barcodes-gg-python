"""Client for the Barcodes.gg API, and offline functions for UPC, EAN and GTIN codes."""
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

__version__ = "0.1.0"
__all__ = ["Client", "BarcodesError", "check_digit", "is_valid", "to_gtin14"]


class BarcodesError(Exception):
    """The API answered with an error, or no usable answer came (status 0)."""

    def __init__(self, message: str, status: int, retry_after: Optional[int] = None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


def check_digit(digits: str) -> Optional[int]:
    """The check digit for a code without its last digit, or None when the text is not a row of digits."""
    if not re.fullmatch(r"[0-9]+", digits):
        return None
    return -sum(int(d) * (1 if i % 2 else 3) for i, d in enumerate(reversed(digits))) % 10


def is_valid(code: str) -> bool:
    """True for 8, 12, 13 or 14 digits with a correct check digit. It does not prove that a product exists."""
    return bool(re.fullmatch(r"[0-9]{8}|[0-9]{12,14}", code)) and check_digit(code[:-1]) == int(code[-1])


def to_gtin14(code: str) -> Optional[str]:
    """A valid code with zeros in front until it has 14 digits, or None.

    A UPC with 12 digits and the same code as an EAN with 13 digits give one result, so it is a good database key.
    """
    return code.zfill(14) if is_valid(code) else None


class Client:
    """Each method returns the decoded JSON. ``token`` is an API token from https://barcodes.gg."""

    def __init__(self, token: str, base_url: str = "https://barcodes.gg/api", timeout: float = 60):
        self._token, self._base_url, self._timeout = token, base_url, timeout

    def barcode(self, code: str) -> Optional[Dict[str, Any]]:
        """The product and the size of a UPC, EAN or GTIN: the keys ``product`` and ``barcode``.

        None when the API has no product for it. Such an answer costs no call.
        """
        return self.get("/v2/barcode/lookup/" + quote(code, safe=""), fields="*")

    def style_code(self, style_code: str) -> List[Dict[str, Any]]:
        """The products of a style code (SKU) such as DD1391-100."""
        return (self.get("/v2/product/lookup/sku/" + quote(style_code, safe="")) or {}).get("results") or []

    def prices(self, style_code: str, **query: Any) -> Optional[Dict[str, Any]]:
        """Resale prices of all sizes of a style code, for example ``sites="stockx,alias", currency="EUR"``."""
        return (self.get("/v2/prices/" + quote(style_code, safe=""), **query) or {}).get("results")

    def prices_by_barcode(self, code: str, **query: Any) -> Optional[Dict[str, Any]]:
        """Resale prices of the one size that a barcode names, or None when there are none."""
        return (self.get("/v2/prices/barcode/" + quote(code, safe=""), **query) or {}).get("results")

    def sold(self, **query: Any) -> Optional[Dict[str, Any]]:
        """Sold listings of eBay: the keys ``summary`` and ``results``.

        Send q, barcode or style_code, for example ``q="lego 75192", site="de", condition="new", days=30``.
        """
        return self.get("/v2/prices/sold", **query)

    def get(self, path: str, **query: Any) -> Optional[Dict[str, Any]]:
        """Any GET endpoint of https://barcodes.gg/openapi.json. None when the API has no result."""
        request = Request(self._base_url + path + ("?" + urlencode(query) if query else ""), headers={
            "Authorization": "Bearer " + self._token,
            "Accept": "application/json",
            "User-Agent": "barcodes-gg-python/" + __version__,
        })
        try:
            with urlopen(request, timeout=self._timeout) as response:
                status, headers, body = response.status, response.headers, response.read()
        except HTTPError as e:
            status, headers, body = e.code, e.headers, e.read()
        except (URLError, OSError) as e:
            raise BarcodesError(str(getattr(e, "reason", e)), 0) from e
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if status != 200 or not isinstance(data, dict):
            wait = headers.get("Retry-After") or ""
            message = data.get("message") if isinstance(data, dict) else None
            raise BarcodesError(message or "HTTP %d" % status, status, int(wait) if wait.isdigit() else None)
        return None if data.get("error") else data


def main() -> None:
    """barcodes-gg check|lookup|prices|sold TEXT"""
    commands = ("check", "lookup", "prices", "sold")
    if len(sys.argv) != 3 or sys.argv[1] not in commands:
        sys.exit("Usage: barcodes-gg check|lookup|prices|sold TEXT\n"
                 "check works offline. The other commands need an API token in BARCODES_TOKEN.")
    command, text = sys.argv[1:]
    if command == "check":
        ok = is_valid(text)
        print("valid, GTIN-14 %s" % to_gtin14(text) if ok else "not valid")
        sys.exit(0 if ok else 1)
    token = os.environ.get("BARCODES_TOKEN")
    if not token:
        sys.exit("Set BARCODES_TOKEN to an API token from https://barcodes.gg")
    client = Client(token)
    try:
        if command == "lookup":
            answer = client.barcode(text)
        elif command == "prices":
            answer = client.prices_by_barcode(text) if text.isdigit() else client.prices(text)
        else:
            answer = client.sold(q=text)
    except BarcodesError as e:
        sys.exit("%s (status %d)" % (e, e.status))
    if answer is None:
        sys.exit("No result")
    print(json.dumps(answer, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
