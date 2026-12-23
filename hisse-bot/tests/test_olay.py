import pandas as pd
import pytest

from hissebot import olay


def test_titles():
    k = olay.kind
    assert k("Yeni İş İlişkisi", "Sözleşme İmzalanması") == "anlasma"
    assert k("Özel Durum Açıklaması", "SÖZLEŞME İMZALANMASI") == "anlasma"
    assert k("Yeni İş İlişkisi", "Sözleşmenin Feshi") is None
    assert k("Özel Durum Açıklaması", "Toplu İş Sözleşmesi imzalanması") is None
    assert k("Özel Durum Açıklaması", "Kapasite Artış Yatırımı") == "yatirim"
    assert k("Maddi Duran Varlık Alımı", None) == "yatirim"
    assert k("Kredi Derecelendirmesi", "Sözleşme imzalanması") is None


def test_amounts():
    f = lambda t: olay.amount(t, 10, 12)
    assert f("toplam 1.250.000,50 TL bedelli") == pytest.approx(1_250_000.5)
    assert f("12,5 milyon ABD Doları ve 3 milyon Avro") == pytest.approx(125e6)
    assert f("2.500.000 USD") == pytest.approx(25e6) and f("3 milyon EURO") == pytest.approx(36e6)
    assert f("3,265 milyar TL") == pytest.approx(3.265e9) and f("1.250 milyon TL") == pytest.approx(1.25e9)
    assert f("37.824.363 milyon USD") == pytest.approx(378_243_630)
    assert f("20 adet araç, 2026 yılında") is None


def test_evening_news_waits_for_the_next_session():
    index = pd.bdate_range("2026-01-05", periods=5)
    def n(i, when):
        return dict(publishDate=when, subject="Yeni İş İlişkisi", summary="x", stockCodes="AAA, BBB", disclosureIndex=i)
    got = olay.collect([n(1, "05.01.2026 10:00:00"), n(2, "05.01.2026 18:30:00"), n(3, "09.01.2026 19:00:00"),
                        n(4, "05.01.2026 11:00:00")], ["AAA"], index)
    assert list(got.gun) == [index[0], index[1]] and list(got.no) == [1, 2]


def test_monthly_average_counts_a_busy_month_once():
    days = ["2026-01-05"] * 10 + ["2026-02-05", "2026-03-05"]
    mean, _, n = olay.average([0.1] * 10 + [0.0, 0.05], days)
    assert mean == pytest.approx(0.05) and n == 12
