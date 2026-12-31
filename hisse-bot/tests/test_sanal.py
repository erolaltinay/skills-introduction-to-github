import json

import pandas as pd
import pytest

from hissebot import haber, sanal
from hissebot.engine import Data  # noqa: F401  (journal data may be unpickled)

T = pd.Timestamp
DAYS = pd.bdate_range("2027-01-04", periods=6)


def test_replay_trades_after_the_decision_and_news_only_sells():
    p = pd.DataFrame({"A": [10, 10, 20, 20, 20, 20.0], "B": [5, 5, 5, 5, 1, 1.0]}, DAYS)
    ds = [dict(tarih="2027-01-04", tur="yenile", hedef=["A", "B"]),
          dict(tarih="2027-01-06", tur="haber", sat=["B"])]
    nav, costs = sanal.replay(ds, p, "bist", equal=False)
    assert nav.iloc[0] == 400_000 and nav.iloc[1] == pytest.approx(400_000 / 1.0025)
    # B was sold at 5 on the 7th, so its later fall to 1 does not hurt.
    assert nav.iloc[-1] == pytest.approx(nav.iloc[3]) and nav.iloc[-1] > 590_000
    assert sanal.held(ds) == ["A"] and costs > 0


def test_equal_renewal_restores_weights():
    p = pd.DataFrame({"A": [10, 10, 30, 30, 60, 60.0], "B": [5.0] * 6}, DAYS)
    ds = [dict(tarih="2027-01-04", tur="yenile", hedef=["A", "B"]),
          dict(tarih="2027-01-06", tur="yenile", hedef=["A", "B"])]
    nav, _ = sanal.replay(ds, p, "bist", equal=True)
    assert nav.iloc[-1] / nav.iloc[3] == pytest.approx(1.5)


def test_missing_price_stops_instead_of_guessing():
    p = pd.DataFrame({"A": [None] * 6}, DAYS, dtype=float)
    with pytest.raises(RuntimeError):
        sanal.replay([dict(tarih="2027-01-04", tur="yenile", hedef=["A"])], p, "us", False)


def test_renewal_only_after_quarter_ends():
    ds = [dict(tarih="2026-12-23", tur="yenile", hedef=[])]
    assert sanal.renewal_due([], T("2026-12-23"))
    assert not sanal.renewal_due(ds, T("2027-02-27"))
    assert sanal.renewal_due(ds, T("2027-03-06"))
    assert not sanal.renewal_due(ds + [dict(tarih="2027-03-06", tur="yenile", hedef=[])], T("2027-03-13"))


def journal(verdict):
    j = sanal.empty_journal()
    names = [[f"S{i:02d}", str(i % 6)] for i in range(40)]
    j["aday"] = {"us": dict(liste=dict(kurallar=names)), "bist": dict(liste=dict(kurallar=names, sakin=names[:30]))}
    j["son_kontrol"] = dict(us="2026-12-23", bist="2026-12-23")
    j["kararlar"]["x"] = dict(piyasa="bist", hisse="S01", tarih="2026-12-01", karar=verdict, neden="", baslik="", baglanti="")
    return j


def test_brake_blocks_only_its_market_and_only_braked_portfolios():
    j = journal("sat")
    sanal.finish(j, T("2026-12-23"))
    own = {k: sanal.held(d) for k, d in j["portfoyler"].items()}
    assert "S01" in own["bist/kurallar"] and "S01" in own["us/kurallar_haber"] and "S01" in own["bist/sakin"]
    assert "S01" not in own["bist/kurallar_haber"] and "S01" not in own["bist/sakin_haber"]
    assert len(own["bist/sakin_haber"]) == 20 and len(own["bist/kurallar_haber"]) == 12
    j["son_kontrol"] = dict(us="2027-01-02", bist="2027-01-02")
    j["kararlar"]["y"] = dict(j["kararlar"]["x"], hisse="S02", tarih="2027-01-01")
    sanal.finish(j, T("2027-01-02"))
    assert j["portfoyler"]["bist/sakin_haber"][-1]["sat"] == ["S02"]
    assert len(j["portfoyler"]["bist/sakin"]) == 1


def test_undecided_or_unchecked_news_blocks_everything():
    with pytest.raises(SystemExit):
        sanal.finish(journal("bekliyor"), T("2026-12-23"))
    with pytest.raises(SystemExit):
        sanal.finish(journal("tut"), T("2026-12-24"))
    with pytest.raises(SystemExit):
        sanal.decide(journal("bekliyor"), "x", "sat", "")


def test_sec_filter():
    r = dict(form=["8-K", "8-K", "10-K", "8-K"], filingDate=["2026-12-01", "2026-12-02", "2026-12-02", "2026-01-01"],
             items=["2.02,9.01", "4.02", "", "1.03"], accessionNumber=["1-1", "1-2", "1-3", "1-4"])
    got = haber.parse_sec("X", 5, json.dumps(dict(filings=dict(recent=r))), T("2026-10-01"))
    assert [(x["id"], x["otomatik"]) for x in got] == [("sec-1-2", True)]


def test_yahoo_filter_skips_adverts_and_roundups():
    def n(title, about):
        return dict(title=title, uuid=title[:5], providerPublishTime=1797984792, relatedTickers=about)
    rows = [n("X hit by accounting probe", ["X"]), n("SHAREHOLDER ALERT: fraud at X", ["X"]),
            n("Fraud fears hit market", list("XABCD")), n("X rises", ["X"])]
    assert len(haber.parse_yahoo("X", json.dumps(dict(news=rows)), T("2026-10-01"))) == 1


def test_kap_filter_keeps_company_statements_only():
    def n(i, cls, subject, summary, codes="AAA, BBB"):
        return dict(publishDate="22.12.2026 10:07:51", disclosureClass=cls, disclosureIndex=i, subject=subject,
                    summary=summary, stockCodes=codes)
    rows = [n(1, "DKB", "Temerrüt İşlemi", "x"), n(2, "ODA", "Özel Durum Açıklaması", "KONKORDATO başvurusu"),
            n(3, "ODA", "İflas Bildirimi", "x"), n(4, "ODA", "Yeni İş İlişkisi", "sözleşme")]
    got = haber.parse_kap(rows, {"AAA"}, T("2026-10-01"))
    assert [(x["id"], x["otomatik"]) for x in got] == [("kap-2-AAA", False), ("kap-3-AAA", True)]


def test_same_day_decision_uses_that_days_close():
    p = pd.DataFrame({"A": [10, 20, 40, 40, 40, 40.0]}, DAYS)
    d = dict(tarih="2027-01-04", tur="yenile", hedef=["A"])
    assert sanal.replay([dict(d, ayni_gun=True)], p, "bist", False)[0].iloc[2] == pytest.approx(1_600_000 / 1.0025)
    assert sanal.replay([d], p, "bist", False)[0].iloc[2] == pytest.approx(800_000 / 1.0025)


def test_only_finished_sessions_are_used():
    day = pd.DatetimeIndex(["2027-01-04"])
    assert not sanal.finished(day, "A.IS", T("2027-01-04 14:00"))[0]
    assert sanal.finished(day, "A.IS", T("2027-01-04 16:00"))[0]
    assert not sanal.finished(day, "SPY", T("2027-01-04 20:30"))[0]


def test_full_text_is_read_when_the_title_says_nothing():
    def n(i, subject, summary):
        return dict(publishDate="16.09.2026 23:10:30", disclosureClass="ODA", disclosureIndex=i, subject=subject,
                    summary=summary, stockCodes="AAA")
    def page(text):
        return ("<a>Haciz soruşturma menüsü</a><div>oda_ExplanationTextBlock|</div></td><td><p>" + text
                + "</p></td></table>iflas<script>soruşturma</script>")
    pages = {1: page("Yürütülen&nbsp;bir SORUŞTURMA kapsamında başkanımız emniyete davet edildi."),
             2: page("Yeni fabrika açıldı."), 3: "<html>bos</html>"}
    seen = []
    rows = [n(1, "Özel Durum Açıklaması", "Kamuoyuna Açıklama"), n(2, "Özel Durum Açıklaması", "Yatırım"),
            n(3, "Haber ve Söylentilere İlişkin Açıklama", "x"), n(4, "Yeni İş İlişkisi", "sözleşme")]
    get = lambda url: seen.append(url) or pages[int(url.split("/")[-1])]
    already = []
    got = haber.read_bodies(rows, {"AAA"}, T("2026-09-01"), already, get)
    assert [x["id"] for x in got] == ["kap-1-AAA", "kap-3-AAA"]
    assert "emniyete davet" in got[0]["baslik"] and "okunamadi" in got[1]["baslik"]
    assert not any(x["otomatik"] for x in got) and already == [1, 2, 3]
    haber.read_bodies(rows, {"AAA"}, T("2026-09-01"), already, get)
    assert len(seen) == 3


def test_cheap_three_starts_the_same_day_and_uses_only_lists_already_written():
    days = pd.bdate_range("2026-12-22", periods=6)
    flat = [10.0] * 6
    price = pd.DataFrame({"A": [9, 10, 11, 11, 11, 11.0], "B": flat, "C": flat, "D": flat, "E": flat}, days)
    lists = [dict(tarih="2026-12-23", ayni_gun=True, liste=["A", "B", "C", "D"]),
             dict(tarih="2026-12-25", liste=["E", "A", "B", "C"])]
    nav, log = sanal.cheap_three(lists, price, "bist")
    assert nav.iloc[0] == 400_000 and set(log.alis[log.hisse.isin(["A", "B", "C"])]) == {days[1]}
    assert log[log.hisse == "A"].iloc[0].satis == days[3]
    assert set(log[log.acik].hisse) == {"B", "C", "D"}      # 24 December could not know the later list


def test_text_of_pages_before_2016():
    page = (r'\\"basliktablometin\\"\\u003eadres\\u003c/td\\u003e \\"basliktablometin\\"\\u003e\\u003cb\\u003e'
            r'5 milyon TL\\r\\n\\ts\\u0026ouml;zleşme\\u003c/b\\u003e \\"disclosureIndex\\":1')
    text = haber.kap_text(page)
    assert text.startswith("adres") and "5 milyon TL sözleşme" in text
    assert haber.kap_text("<html>bos</html>") is None


def test_cut_off_kap_answer_is_an_error(monkeypatch):
    monkeypatch.setattr(haber, "fetch", lambda *a, **k: b'"mkkMemberOid":"x1","stockCode":"AAA"')
    monkeypatch.setattr(haber, "kap_search", lambda *a: [{}] * haber.KAP_LIMIT)
    with pytest.raises(RuntimeError, match="kesik"):
        haber.tr_news(["AAA"], T("2026-10-01"), "x")


def test_day_without_share_prices_is_not_used():
    days = pd.to_datetime(["2026-12-22", "2026-12-23", "2026-12-24"])
    price = pd.DataFrame({"XU100.IS": [1.0, 2, 3], **{f"S{i}.IS": [1.0, None, 3] for i in range(20)}}, days)
    price.loc["2026-12-24", "S0.IS"] = None              # one halted share does not stop the report
    assert list(sanal.open_days(price, "XU100.IS", [c for c in price if c != "XU100.IS"])) == [days[0], days[2]]


def test_lost_closes_come_back_from_other_records(monkeypatch):
    days = pd.to_datetime(["2026-12-21", "2026-12-22", "2026-12-23"])
    new = pd.DataFrame({"XU100.IS": [1.0, 2, 3], "A.IS": [5.0, 5, None], "B.IS": [4.0, 4, None],
                        "C": [7.0, 7, None]}, days)
    old = pd.DataFrame({"A.IS": [10.0, 10, 12]}, days)       # stored before a 2-for-1 adjustment
    monkeypatch.setattr(sanal.bist, "recent", lambda t, *a: pd.Series([4.0, 4, 4.4], days))
    got = sanal.fill_gaps(new, old, days[2], "x").loc[days[2]]
    assert got["A.IS"] == 6 and got["B.IS"] == pytest.approx(4.4) and pd.isna(got["C"])


def test_gap_bot_section_is_optional_and_counts_trades(tmp_path):
    assert sanal.gap_bot(str(tmp_path)) == []
    (tmp_path / "fark").mkdir()
    (tmp_path / "fark" / "durum.json").write_text('{"kar": -5.0, "saniye": 600, "tarama": 290}')
    (tmp_path / "fark" / "firsatlar.csv").write_text("zaman,al\n1,a\n2,b\n")
    text = "\n".join(sanal.gap_bot(str(tmp_path)))
    assert "| 995.00 | -%0,5 | 10 dakika | 290 | 2 | 0 |" in text
