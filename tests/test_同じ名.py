import importlib.util
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("compose_for_name_test", ROOT / "scripts" / "compose.py")
compose = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compose)


class 同じ名のテスト(unittest.TestCase):

    def test_施設の催しのあとの施設の紹介は14日止める(self):
        # 2026-11-24 運用部・ぎふあいち：11/22「東山動植物園 もみじ狩り」のあと、11/25 に予備の「東山動植物園」が入った
        元 = compose._地名
        compose._地名 = 元 | {"東山動植物園", "名古屋市"}
        try:
            前 = {"text": "【紅葉】…", "scheduled_at": "2026-11-22T08:00:00+09:00",
                  "thread": ["名古屋｜東山動植物園 もみじ狩り（11/14〜12/6）\n…\n出典元：https://a.example/"]}
            記 = compose.名の記録([前], date(2026, 11, 25))
            紹介 = {"text": "名古屋の「東山動植物園」は…", "thread": ["名古屋｜東山動植物園\n…\n出典元：https://b.example/"]}
            self.assertIn("東山動植物園", compose.名で止める理由(紹介, 記) or "")
            # 同じ施設の別の催しは、施設の決まりでは止めない
            催し = {"text": "11月28日、東山動植物園で…", "thread": ["名古屋｜東山動植物園 夜の動物園（11/28）\n…\n出典元：https://c.example/"]}
            self.assertIsNone(compose.名で止める理由(催し, 記))
        finally:
            compose._地名 = 元

    def test_見出しの施設は地名の一覧にあっても数える(self):
        # 2026-11-16 運用・ぎふあいち：地名の一覧の「名古屋港水族館」が数えられず、11/5 のあと 11/16・11/17 にまた入った
        元 = compose._地名
        compose._地名 = 元 | {"名古屋港水族館", "名古屋市"}
        try:
            e = {"text": "名古屋港水族館（名古屋市港区）の入館料は…", "thread": ["名古屋市港区｜名古屋港水族館\n大人2,030円\n出典元：https://nagoyaaqua.jp/fee/"]}
            self.assertIn("名古屋港水族館", compose.名前たち(e))
            # 市町村区の名前だけの見出しは、今までどおり数えない
            self.assertNotIn("名古屋市", compose.名前たち({"thread": ["愛知｜名古屋市\n…"]}))
        finally:
            compose._地名 = 元
    def test_長い英字の催し名も名として拾う(self):
        # 10/17 石川：32字の催し名が拾えず、4日あけで同じ催しを2回出した
        e = {"text": "小松市のアル・プラザ小松で「BON BON OYATSU MARKET in KOMATSU」が開かれるそうです。"}
        self.assertIn("BON BON OYATSU MARKET in KOMATSU", compose.名前たち(e))

    def test_ふつうの名も拾う(self):
        self.assertIn("ダイナソーフェス", compose.名前たち({"text": "「ダイナソーフェス」を開催"}))

    def test_返信の見出しの名も拾う(self):
        # 10/21 石川：「」の無い催しが、10/19 と 10/22 に出た
        前 = {"text": "兼六園の雪吊りは…", "thread": ["金沢｜兼六園雪吊り作業（11/1〜12月中旬）\n…\n出典元：https://a/"]}
        後 = {"text": "【石川の雪吊り 2026】…", "thread": ["金沢｜兼六園雪吊り作業（11/1〜）\n…\n出典元：https://b/"]}
        self.assertIn("兼六園雪吊り作業", compose.名前たち(前))
        self.assertTrue(compose.名前たち(前) & compose.名前たち(後))
        self.assertIn("金沢城公園・玉泉院丸庭園ライトアップ",
                      compose.名前たち({"thread": ["金沢｜金沢城公園・玉泉院丸庭園ライトアップ\n和楽器の音…"]}))

    def test_7日以内の見出しの名で止める(self):
        前 = {"id": "a", "scheduled_at": "2026-10-20T21:00:00+09:00", "text": "夜のライトアップ",
              "thread": ["金沢｜金沢城公園・玉泉院丸庭園ライトアップ\n…"]}
        名記 = compose.名の記録([前], date(2026, 10, 22))
        後 = {"text": "庭を見たあと…", "thread": ["金沢｜金沢城公園・玉泉院丸庭園ライトアップ\n最終入園は20:45"]}
        if compose.同じ名を見る:
            self.assertIn("7日あける", compose.名で止める理由(後, 名記))

    def test_朝のまとめの見出しは数えない(self):
        朝 = {"id": "m", "scheduled_at": "2026-10-19T06:00:00+09:00", "text": "今日で終わる催し2つ\n\n① なにか展\n② べつの展",
              "thread": ["金沢｜なにか展（10/19まで）\n…"]}
        self.assertNotIn("なにか展", compose.名の記録([朝], date(2026, 10, 22)))

    def test_朝の1件の紹介は7日の数えに入れる(self):
        # 2026-12-01 運用部・福井：12/2 6:00 の「ふくい星空写真展」が、11/26 6:00 の同じ催しから6日で入った
        朝 = {"id": "s", "scheduled_at": "2026-11-26T06:00:00+09:00",
              "text": "坂井市のエンゼルランドふくいで、「ふくい星空写真展2026」が開かれています。12月20日（日）までです。",
              "thread": ["坂井｜ふくい星空写真展2026\n…"]}
        名記 = compose.名の記録([朝], date(2026, 12, 2))
        self.assertIn("ふくい星空写真展2026", 名記)
        後 = {"text": "坂井市のエンゼルランドふくいで、「ふくい星空写真展2026」が開かれています。", "thread": ["坂井｜ふくい星空写真展2026\n…"]}
        if compose.同じ名を見る:
            self.assertIn("7日あける", compose.名で止める理由(後, 名記) or "")
        self.assertFalse(compose.並べる投稿か(後["text"]))
        self.assertTrue(compose.並べる投稿か("今日かぎりの催し2つ\n\n① なにか展\n② べつの展"))

    def test_お知らせの日付だけでは会期とみない(self):
        # 2026-12-01 運用部・福井：返信の「おしらせ（11/25付）」で会期があるとみて、「案内されています」だけの本文が通った
        文 = "坂井市のエンゼルランドふくいで、「ふくい星空写真展2026」が案内されています。\n\n受付不要で、科学館に立ち寄れる写真展です。"
        返信 = ["坂井｜ふくい星空写真展2026\nエンゼルランドふくいのおしらせ（11/25付）に【受付不要】として載っています。"]
        self.assertTrue(compose.日時の無い催しか(文, 返信))
        self.assertFalse(compose.日時の無い催しか(文, ["坂井｜ふくい星空写真展2026（11/14〜12/20）"]))

    def test_先の日に手で入れた名も避ける(self):
        # 10/23 運用部・福井：先の日に手で入れた店を、その晩の作成がネタ帳から先に使った
        先 = {"id": "h", "scheduled_at": "2026-10-24T09:00:00+09:00", "text": "「越ノ龍」が新しくオープン"}
        名記 = compose.名の記録([先], date(2026, 10, 23))
        self.assertIn("越ノ龍", 名記)
        if compose.同じ名を見る:
            self.assertIn("7日あける", compose.名で止める理由({"text": "「越ノ龍」の話"}, 名記))
        # お店は14日あける（2026-10-28 代表「14日にして」）。15日より先と、対象日そのもの（同じ日の重なりは別に見ている）は入れない
        self.assertIn("越ノ龍", compose.名の記録([先], date(2026, 10, 16)))
        self.assertNotIn("越ノ龍", compose.名の記録([先], date(2026, 10, 9)))
        self.assertNotIn("越ノ龍", compose.名の記録([先], date(2026, 10, 24)))
    def test_催しは7日_お店は14日(self):
        # 2026-10-28 代表「14日にして」：お店・施設・宿は14日、催しは7日のまま
        店 = {"id": "s", "scheduled_at": "2026-10-18T12:00:00+09:00", "text": f"福井市の居酒屋「てんやわんや」がオープンしました。\n\n{compose.検索語_お店}"}
        催し = {"id": "e", "scheduled_at": "2026-10-18T13:00:00+09:00", "text": f"10月20日、「ダイナソーフェス」が開かれます。\n\n{compose.検索語}"}
        名記 = compose.名の記録([店, 催し], date(2026, 10, 29))
        self.assertTrue(compose.名が近い("てんやわんや", 名記, False))
        self.assertTrue(compose.名が近い("てんやわんや", 名記, True))
        # 催しを催しとしてもう一度出すときだけ、8日目から出してよい
        self.assertFalse(compose.名が近い("ダイナソーフェス", 名記, True))

    def test_前が催しの語でも今回お店なら14日(self):
        # 2026-10-29 運用部・福井：10/20 に「福井イベント」で終わる文で出した茶寮うおとめを、10/30 にお店として出しかけた
        前 = {"id": "a", "scheduled_at": "2026-10-20T08:00:00+09:00", "text": f"越前市の「茶寮うおとめ」で甘味。\n\n{compose.検索語}"}
        名記 = compose.名の記録([前], date(2026, 10, 30))
        if compose.同じ名を見る:
            self.assertIsNotNone(compose.名で止める理由({"text": f"越前市のカフェ「茶寮うおとめ」がオープンしました。\n\n{compose.検索語_お店}"}, 名記))
            self.assertIsNone(compose.名で止める理由({"text": f"「茶寮うおとめ」で11月に催しが開かれます。\n\n{compose.検索語}"}, 名記))

    def test_問いかけは名前の重なりで止めない(self):
        # 2026-10-29 運用部・石川：問いの言葉「冬の合図」が名前と見なされて 14:00 が落ちた
        前 = {"id": "q", "scheduled_at": "2026-10-23T14:00:00+09:00", "text": "あなたの「冬の合図」はどれですか？"}
        名記 = compose.名の記録([前], date(2026, 10, 30))
        self.assertIsNone(compose.名で止める理由({"text": "今年の「冬の合図」、どれを感じましたか？\n\n・雪吊り"}, 名記))

    def test_並べる投稿から7日以内の名の行を外す(self):
        # 10/24 運用部・石川：10/22 に出したナイトミュージアムが 10/25 6:00 の並べる投稿に入っていた
        名記 = {"ナイトミュージアム": ("2026-10-22", 19)}
        t = "今日で終わる催し3つ\n\n①「ナイトミュージアム」\n金沢市\n②「秋の茶会」\n小松市\n③「菊花展」\n白山市\n\n石川イベント"
        新, 外した = compose.並べる投稿から外す(t, 名記)
        self.assertEqual([n for n, _ in 外した], ["ナイトミュージアム"])
        self.assertNotIn("ナイトミュージアム", 新)
        self.assertIn("①「秋の茶会」", 新)
        self.assertIn("②「菊花展」", 新)
        self.assertTrue(新.endswith("石川イベント"))
        # 外すと1行しか残らないときは外さない
        t2 = "①「ナイトミュージアム」\n②「秋の茶会」"
        # 外すと2行未満になるときは、投稿ごと外す（2026-10-29 運用部・石川）
        self.assertIsNone(compose.並べる投稿から外す(t2, 名記)[0])

    def test_かぎかっこの無い行の名も見る(self):
        # 2026-10-31 運用部・石川：「① 🏯 わたしの本（金沢市・…）」の行は「」が無く、7日以内でも残っていた
        名記 = {"わたしの本": ("2026-10-26", 15), "第22回石川県立大学学園祭 響緑祭": ("2026-10-27", 21)}
        t = "今日かぎりの催し3つ\n\n① 🏯 わたしの本（金沢市・10/31〜11/1）\n② 🏙 響緑祭（野々市市・10/31〜11/1）\n③ 🏯 にわ（金沢市）\n④ 🍁 菊花展（白山市）\n\n石川イベント"
        新, 外した = compose.並べる投稿から外す(t, 名記)
        self.assertEqual(sorted(n for n, _ in 外した), sorted(名記))
        self.assertIn("① 🏯 にわ（金沢市）", 新)   # 3字に満たない名は照らさない
        self.assertIn("② 🍁 菊花展（白山市）", 新)

    def test_びっくりの入った店名も名前とみる(self):
        # 2026-11-02 運用部・福井：「おかわり!!ハンバーグ グリエ・ミア！」が名と見なされず、9日で2回目に出た
        self.assertEqual(compose.名前たち({"text": "「おかわり!!ハンバーグ グリエ・ミア！」"}), {"おかわり!!ハンバーグ グリエ・ミア"})
        self.assertEqual(compose.名前たち({"text": "「どこに行く？」"}), set())
        self.assertEqual(compose.名前たち({"text": "「行こうか！」"}), set())


if __name__ == "__main__":
    unittest.main()


class サイトへの返信のテスト(unittest.TestCase):
    def test_金曜19時はトップ_月水6時は月のページ_ほかは無し(self):
        from datetime import date
        金 = compose.サイトへの返信(19, date(2026, 10, 23), "p-1")
        self.assertIn("utm_campaign=weekend&utm_content=p-1", 金)
        月 = compose.サイトへの返信(6, date(2026, 10, 26), "p-2")
        self.assertIn("utm_campaign=month&utm_content=p-2", 月)
        self.assertIsNone(compose.サイトへの返信(6, date(2026, 10, 27), "p-3"))
        self.assertIsNone(compose.サイトへの返信(12, date(2026, 10, 23), "p-4"))


class WeekendCountTest(unittest.TestCase):
    def test_count_and_thread(self):
        # 2026-11-05 運用部・石川：今週末の石川が「3選」なのに2件で、返信とも違う催しだった
        text = "【石川】今週末の石川 3選\n\n① 🏯 近江町マーケット（金沢市・11/7）\n② ✈️ 手話ステージ（小松市・11/8）\n\n石川イベント"
        thread = ["金沢｜近江町マーケット（11/7）\n説明", "白山｜白山鳥越 新そばまつり（11/7-8）\n説明", "今週末の石川のイベントを、土日に分けてまとめています\nhttps://example.com"]
        新, 返 = compose.まとめの数と返信をそろえる(text, thread)
        self.assertTrue(新.startswith("【石川】今週末の石川 2選"))
        self.assertEqual(len(返), 2)
        self.assertTrue(返[0].startswith("金沢｜近江町"))
        self.assertTrue(返[1].startswith("今週末"))


class NightShopTest(unittest.TestCase):
    def test_night_shop(self):
        from datetime import date
        t = "金沢市の中華「ちむ福」。\n営業時間は18:00〜22:30です。"
        self.assertIsNotNone(compose.合わない理由(t, date(2026, 11, 6), 12))
        self.assertIsNone(compose.合わない理由(t, date(2026, 11, 6), 17))
        self.assertIsNone(compose.合わない理由("営業時間は11:00〜16:00です。", date(2026, 11, 6), 12))


class SpareDedupeTest(unittest.TestCase):
    """2026-11-09 運用部・ぎふあいち：同じ施設の予備が何本もたまった"""

    def test_same_facility_not_added_twice(self):
        from datetime import date
        p = lambda t: {"text": t, "thread": ["出典元：https://example.com/" + str(abs(hash(t)) % 1000)], "until": "常設"}
        出 = compose.予備にする([p("下呂市の「下呂温泉合掌村」は合掌造りの村です。"), p("下呂市の「下呂温泉合掌村」は合掌造りの家が並ぶ村です。")],
                            date(2026, 11, 10), {}, set(), 既にある名=set())
        self.assertEqual(len(出), 1)
        出 = compose.予備にする([p("名古屋の「でんきの科学館」は入館無料です。")], date(2026, 11, 10), {}, set(), 既にある名={"でんきの科学館"})
        self.assertEqual(出, [])
