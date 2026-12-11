# Interactive System Map

システムの全体構造と、利用者や運用担当がたどる経路を、1枚のHTMLで共有するためのスキルとテンプレートです。保存したHTMLはネットワークなしで開けます。

- **構造図**では元画像を見ながら、部品をクリックして役割やつながりを読めます。
- **部品図（SVG）**では同じ部品と接続を、拡大しても読める図で確認できます。
- **経路**では出発点と目的から、通る部品と矢印が両方の図で強調されます。

## サンプルを開く

[架空の図書館システムのHTML](examples/library-map.html)をダウンロードし、ブラウザで開きます。「図書館員 → 貸出を登録する」を選び、構造図と部品図を切り替えると、同じ経路を追えます。

![架空の図書館システムの構造図](examples/library-original.png)

## 別のシステムの図を作る

エージェントに [SKILL.md](SKILL.md) とシステムの資料を渡し、「このスキルで、利用者の操作と配備の経路を追える単体HTMLを作って」と依頼できます。

手元で組み立てる場合は [サンプルJSON](examples/library-map.json) をコピーし、[データの書き方](references/map-data.md)に沿って部品と経路を入れ替えます。Python 3で生成できます。

```sh
python3 scripts/build-map.py examples/library-map.json system-map.html --image examples/library-original.png
```

元画像がないときは `--image` を省くと、SVGの部品図を使うHTMLができます。テンプレートの見た目や操作を変更する場合は [map.template.html](assets/map.template.html) を編集して再生成します。

## 元画像を作る

[ChatGPT・Nano Banana向け画像生成プロンプト](references/image-prompts.md)に、システムの実際の部品名と接続を入れます。中央を本線、左を配備・運用、右を外部連携・監視とする指示に加え、文字と矢印を後から載せる場合の指示も収録しています。
