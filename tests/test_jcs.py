# SPDX-License-Identifier: Apache-2.0
"""RFC 8785 JSON Canonicalization Scheme."""
import json

import pytest

from arca_validate.jcs import CanonicalizationError, canonicalize


def test_rfc8785_sample():
    """The sample of RFC 8785 section 3.2.2; the string is built from code points to avoid escaping mistakes."""
    s = "".join(map(chr, [0x20AC, 0x24, 0x0F, 0x0A, 0x41, 0x27, 0x42, 0x22, 0x5C, 0x5C, 0x22, 0x2F]))
    value = json.loads(json.dumps({"numbers": [333333333.33333329, 1e30, 4.50, 2e-3, 1e-27], "string": s,
                                   "literals": [None, True, False]}))
    expected = ('{"literals":[null,true,false],"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],'
                '"string":"€$\\u000f\\nA\'B\\"\\\\\\\\\\"/"}').encode("utf-8")
    assert canonicalize(value) == expected


@pytest.mark.parametrize("number, text", [
    (0, "0"), (-0.0, "0"), (1, "1"), (-1.5, "-1.5"), (4.5, "4.5"), (0.002, "0.002"), (1e-7, "1e-7"),
    (0.000001, "0.000001"), (123e-9, "1.23e-7"), (1e20, "100000000000000000000"), (1e21, "1e+21"),
    (1e30, "1e+30"), (5e-324, "5e-324"), (1.7976931348623157e308, "1.7976931348623157e+308"),
    (2**53, "9007199254740992"), (2**53 + 1, "9007199254740992"), (1700000000, "1700000000"),
])
def test_numbers(number, text):
    assert canonicalize(number) == text.encode()


def test_keys_sorted_by_utf16_code_units():
    # U+1F600 is a surrogate pair (D83D DE00) and sorts before U+FB33, unlike code point order.
    value = {"\ufb33": 4, "\U0001F600": 2, "\u20ac": 1, "a": 3}
    assert canonicalize(value) == '{"a":3,"\u20ac":1,"\U0001F600":2,"\ufb33":4}'.encode("utf-8")


def test_control_characters_and_no_whitespace():
    assert canonicalize({"k": "a\u0001b\tc", "l": [1, {"m": None}]}) == b'{"k":"a\\u0001b\\tc","l":[1,{"m":null}]}'


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), {1: "x"}, {"set": {1}}])
def test_rejects_non_json(bad):
    with pytest.raises(CanonicalizationError):
        canonicalize(bad)
