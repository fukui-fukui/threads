import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("compose_for_facts_test", ROOT / "scripts" / "compose.py")
compose = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compose)


class ShopFactsTest(unittest.TestCase):
    # 2026-11-08 運用部・石川：「営業時間や定休日は、お店のInstagramで確かめて」の文で、Instagram だけの予備が通った
    def test_prompt_to_check_is_not_a_fact(self):
        t = "10月28日（水）にオープンした、金沢市横川の杏仁豆腐の店「杏仁豆腐TOKYO 金沢店」。\n営業時間や定休日は、お店のInstagramで確かめてから出かけるのがよさそうです。"
        self.assertFalse(compose.店の事実がある(t))

    def test_facts(self):
        self.assertTrue(compose.店の事実がある("営業は11:00〜18:00です。"))
        self.assertTrue(compose.店の事実がある("定休日は月曜です。"))
        self.assertTrue(compose.店の事実がある("金沢市野町2-3-4にあります。"))

    def test_営業していますだけの予備の店は使わない(self):
        # 2026-12-02 運用部・福井：12/3 17:00 予備の「茶寮うおとめ」が、返信の住所だけで通った
        薄 = {"text": "越前市吾妻町の老舗料亭「うおとめ」には、お昼に使える「茶寮うおとめ」があります。\n\n夜営業の料亭が、昼の時間に茶寮として営業しています。\n\n福井グルメ",
              "thread": ["越前｜茶寮うおとめ\n越前市吾妻町1-45。\n出典元：https://fupo.jp/article/newopenlist/"]}
        self.assertIn("住所だけ", compose.薄い予備(薄) or "")
        # 2文目に中身（何がある・何を出す）があれば使う
        良 = {"text": "あわら温泉街に、宝石発掘体験の施設「トレジャーマイニング」があります。\n\n川の砂利から探す「リバーエリア」と、砂の中から掘る「鉱山エリア」があります。\n\n福井おでかけ",
              "thread": ["あわら｜トレジャーマイニング\n北陸初の宝石発掘体験施設です。\n出典元：https://urala.today/264618/"]}
        self.assertIsNone(compose.薄い予備(良))
        # 返信に営業時間があれば使う
        時間 = dict(薄, thread=["越前｜茶寮うおとめ\n11:30〜14:00。\n出典元：https://fupo.jp/article/x/"])
        self.assertFalse(compose.中身の無い店か(時間["text"], 時間["thread"]))

    def test_知らせの日は会期とみない_案内していますも見る(self):
        # 2026-12-02 運用部・福井：12/3 10:00 小浜のライトアップが「11月30日に発表」で会期ありとみなされた
        文 = "小浜市の道の駅 若狭おばまが、「まちの駅ライトアップスタート」を案内しています。\n\n小浜のまちの駅で、ライトアップが始まりました。"
        self.assertTrue(compose.日時の無い催しか(文, ["小浜｜まちの駅ライトアップ\n道の駅 若狭おばまが11月30日に発表しました。"]))
        # 冬季などの季節の期間は会期とみる
        移設 = "大野市の「野」のモニュメントが、冬のあいだ「ホロッサ！」へ移されると、越前おおの観光が案内しています。"
        self.assertFalse(compose.日時の無い催しか(移設, ["大野｜「野」のモニュメント 冬季移設\n越前おおの観光が11月27日に案内しました。"]))

    def test_出典に無いことをページで確かめられますと書かない(self):
        self.assertEqual(compose.載っていない文を外す("道の駅が発表しました。詳しい点灯時間などは、道の駅のページで確かめられます。"), "道の駅が発表しました。")


if __name__ == "__main__":
    unittest.main()
