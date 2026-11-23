"""税金の研究、読めますか：OpenAlex に記録された「日本学術振興会（科研費など）」の助成を受けた論文が、
誰でも無料で読める形（オープンアクセス）になっているかを、大学・分野・出版社ごとに数える。"""
import datetime as dt
import os

from lib import oc

API = "https://api.openalex.org"
ROR = "https://ror.org/00hhkn466"   # Japan Society for the Promotion of Science
YEARS = 5


def q(path, **params):
    params.setdefault("mailto", os.environ.get("OPENALEX_MAILTO", "arai-sarai-data@proton.me"))
    if os.environ.get("OPENALEX_KEY"):
        params["api_key"] = os.environ["OPENALEX_KEY"]
    return oc.get(API + path, params=params, as_json=True)


def group(filt, by):
    out = {}
    d = q("/works", filter=filt, group_by=by, per_page=200)
    for g in d.get("group_by", []):
        out[g["key"]] = (g.get("key_display_name") or g["key"], g["count"])
    return out


def run():
    f = q("/funders", filter="ror:" + ROR)
    oc.check(f.get("results"), "OpenAlexで日本学術振興会が見つかりません")
    fid = f["results"][0]["id"].rsplit("/", 1)[-1]
    y1 = dt.date.today().year - 1
    y0 = y1 - YEARS + 1
    base, total = None, 0
    for key in ("funders.id", "grants.funder"):   # API の新旧どちらの書き方にも対応
        b = "%s:%s,publication_year:%d-%d,type:article" % (key, fid, y0, y1)
        try:
            n = q("/works", filter=b, per_page=1)["meta"]["count"]
        except oc.DataError:
            continue
        if n > total:
            base, total = b, n
    oc.check(base, "OpenAlexの助成元フィルタが使えません")
    oa = q("/works", filter=base + ",is_oa:true", per_page=1)["meta"]["count"]
    oc.check(total > 50000, "助成論文数が少なすぎます(%d)" % total)

    def table(by, minn):
        a, b = group(base, by), group(base + ",is_oa:true", by)
        rows = []
        for k, (name, n) in a.items():
            if n < minn or k in ("unknown", None):
                continue
            o = b.get(k, (name, 0))[1]
            rows.append({"name": name, "n": n, "oa": o, "closed": n - o, "rate": o / n})
        return rows

    period = "%d〜%d年" % (y0, y1)
    meth = ("OpenAlex（論文の公開データベース）で、助成元に日本学術振興会が記載された%sの論文（type: article）を数えました。"
            "「無料で読める」はOpenAlexの is_oa（出版社サイト・リポジトリ等のどこかで無料で読める版がある）に基づきます。"
            "助成の記載がない論文は数えられないため、実際の助成論文はもっと多い可能性があります。" % period)
    cols = [{"key": "name", "label": "名前"},
            {"key": "rate", "label": "無料で読める割合", "type": "num", "fmt": "pct", "bar": True},
            {"key": "closed", "label": "有料の壁がある論文", "type": "num"},
            {"key": "n", "label": "助成論文数", "type": "num"}]
    inst = table("authorships.institutions.id", 300)
    inst = [r for r in inst if r]
    field = table("primary_topic.field.id", 100)
    pub = table("primary_location.source.publisher_lineage", 300)
    R = []
    for rid, tab, title, rows, desc in [
        ("inst_low", "大学・研究機関", "税金の研究が読みにくい大学・研究機関（%s）" % period, sorted(inst, key=lambda x: x["rate"]),
         "助成論文300本以上の機関で、無料で読める割合が低い順。"),
        ("field", "分野", "分野別・無料で読める割合", sorted(field, key=lambda x: x["rate"]), "割合が低い分野ほど、一般の人が成果に触れにくい。"),
        ("pub", "出版社", "科研費論文の掲載先と、有料の壁", sorted(pub, key=lambda x: -x["closed"]),
         "助成論文の掲載先の出版社。有料の壁（購読しないと読めない）がある論文が多い順。"),
    ]:
        R.append({"id": rid, "tab": tab, "title": title, "desc": desc, "rows": rows, "columns": cols, "method": meth,
                  "share_label": "name", "share_value": "rate" if rid != "pub" else "closed"})
    # 撤回された助成論文
    ret = q("/works", filter=base.replace("type:article", "is_retracted:true"), per_page=100, sort="cited_by_count:desc")
    rrows = [{"title": (w.get("title") or "")[:120], "title_url": w.get("doi") or w.get("id"), "year": w.get("publication_year"),
              "cited": w.get("cited_by_count")} for w in ret.get("results", [])]
    if rrows:
        R.append({"id": "retracted", "tab": "撤回論文", "title": "撤回された科研費論文（引用数順）",
                  "desc": "助成を受けて出版されたのち撤回された論文。撤回の理由は不正とは限りません（単純な誤りの訂正など）。",
                  "rows": rrows, "method": meth + " 撤回の判定は OpenAlex の is_retracted による。",
                  "columns": [{"key": "title", "label": "論文", "type": "link"},
                              {"key": "year", "label": "年", "type": "num"},
                              {"key": "cited", "label": "被引用数", "type": "num", "bar": True}],
                  "share_label": "title", "share_value": "cited"})
    search = [{"n": r["name"], "s": "無料で読める %.0f%%" % (r["rate"] * 100),
               "k": [["助成論文", format(r["n"], ",")], ["有料の壁", format(r["closed"], ",")]]} for r in inst]
    meta = {"data_period": period,
            "stats": [{"label": "日本学術振興会の助成論文（%s）" % period, "value": total, "unit": "本"},
                      {"label": "誰でも無料で読める", "value": oa / total, "fmt": "pct"},
                      {"label": "有料の壁がある", "value": total - oa, "unit": "本"}],
            "sources": [{"name": "OpenAlex", "org": "OurResearch", "url": "https://openalex.org/", "license": "CC0",
                         "retrieved": oc.today()}]}
    oc.write(meta, R, search=search)


if __name__ == "__main__":
    oc.main(run)
