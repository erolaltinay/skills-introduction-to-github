import json

import pandas as pd

from hissebot.bist import parse_prices, parse_reports, published


def test_prices_are_sorted_and_zero_is_missing():
    row = dict(PD=5, HGDG_HACIM=9, END_DEGER=1, DD_DEGER=2)
    p = parse_prices(json.dumps(dict(value=[
        dict(row, HGDG_TARIH="05-01-2010", HGDG_KAPANIS=0),
        dict(row, HGDG_TARIH="04-02-2009", HGDG_KAPANIS=3)])))
    assert p.index[0] == pd.Timestamp("2009-02-04") and p.price.isna().tolist() == [False, True]
    assert parse_prices('{"value": []}').empty


def test_reports_pick_right_year_and_skip_empty_years():
    items = {"3Z": (8, 7), "2O": (50, 40), "1BL": (100, None), "3D": (30, 20), "4C": (None, 5)}
    r = parse_reports("X", "XI_29", [2023, 2022], json.dumps(dict(
        value=[dict(itemCode=k, value1=a, value2=b) for k, (a, b) in items.items()])))
    assert len(r) == 1 and r[0]["net_income"] == 8 and r[0]["cfo"] is None
    assert r[0]["available"] == published(2023) > pd.Timestamp("2024-05-20")
