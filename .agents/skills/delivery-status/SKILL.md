---
name: delivery-status
description: 仕入から納品までの滞留を一覧する。「新商品状況一覧」「今郵送中の新商品」「輸送中の新商品」では初回仕入れの進捗を確認する。
---

# /delivery-status コマンド

「今どこで止まっているか」を工程ごとに出す。**読むだけで何も書き換えない。**

```bash
cd /Users/wadaatsushi/Documents/automation/procurements/management-helper/python && \
  python3 main.py delivery-status
```

| オプション | 既定 | 説明 |
|---|---|---|
| `--stale-days` | 14 | この日数を超えた行に `⚠️` を付け、見出しに件数を出す |

## 新商品状況一覧

「新商品状況一覧」や「今郵送中の新商品」では次を実行する。

```bash
cd /Users/wadaatsushi/Documents/automation/procurements/management-helper/python && \
  python3 main.py delivery-status --new-products
```

対象は仕入管理の仕入回数が1の行。商品名のAmazonリンク、数量、到着日、梱包依頼日（納品指示日）、発送日を表示する。イーウー到着待ちには発注日も表示する。日付の空欄は「未記録」と記載し、注文番号や納品プラン別名が取得できた場合は併記する。CLIの「発送指示待ち」は、一覧では「イーウー到着済み・発送日未記録」と記載する（梱包依頼済みも含む）。全体の一覧では工程ごとの件数を示し、空の工程は0件とする。輸送中だけを聞かれた場合はAmazon倉庫到着待ちの件数を最初に答える。イーウー到着待ちは仕入先からの発送確認を意味しないため、到着待ちとして記載する。確認日と仕入管理シートに基づくことを明記する。

### 発売準備

一覧の商品ASINをまとめて、既存のLinear発売台帳から読み取る。

```bash
python3 /Users/wadaatsushi/Documents/automation/management/read_launch_progress.py ASIN ...
```

物流の表に「発売準備」列を追加し、Linearの完了数 / 実際の工程数と、工程順で最初の未完了作業を表示する。Doneを完了と数え、Canceledは完了数・対象工程数から除く。個別商品の状況確認では完了・未完了の工程も示す。自社ASINで一致しないときは「Linear台帳にASIN一致なし」、取得失敗は「Linear取得不可」と記載する。仕入管理とLinearの工程状態に差があれば両方を示す。

## 3つの工程

仕入管理シートの**列の値**から判定する（`domain/shipment/delivery_stage.py`）。

| 工程 | 条件 | まとめる単位 | 経過日数の起点 |
|---|---|---|---|
| **イーウー到着待ち** | 到着日が空 | 注文番号 | 購入日 |
| **発送指示待ち** | 到着日あり・発送日が空 | 納品分類 | 到着日 |
| **Amazon倉庫到着待ち** | 発送日あり・受領日が空 | プラン別名 | 発送日 |

受領日が入っているか**在庫数が入っていれば受領済み**として除外する。
受領日は入れ忘れがあるが、在庫が立っていれば Amazon には入っている。

### 「状態」列は判定に使わない

状態は他列から導出される `ifs` 数式なので、入力条件にすると
「状態が決まらないから処理されない → 列が埋まらないから状態が決まらない」で循環する。
過去に `TARGET_STATUSES` で同じ罠を踏んでいる。**列の値を直接見ること。**

## 何を見るか

- **イーウー到着待ち**: 14日を超えたら `/update-arrival` が Todoist へ積む。
  買付完了日が空のまま止まっていることがあるので、長いものは Chatwork で確認する
- **発送指示待ち**: `/request-shipment` の対象。納品分類ごとに納品プランが分かれる
- **Amazon倉庫到着待ち**: `/confirm-shipment` 済みで受領待ち。
  受領されているのにシートが空なだけのことも多いので、まず `main.py update-status` を流す

## 似たコマンドとの違い

| コマンド | 見るもの |
|---|---|
| `delivery-status` | **全工程**。今どこに何個溜まっているか |
| `inquire-undelivered` | Amazon 未受領のみ。SP-API で受領数まで照合し、Chatwork へ問い合わせ文を送れる |
| `/update-arrival`（automate-yiwu） | イーウー未到着のみ。到着日を埋め、遅延を daily note と Todoist へ出す |

`delivery-status` は一覧するだけなので、**問い合わせや書き込みは上の2つを使う**。
