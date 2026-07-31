# Magna Carta Hiena — USB フラッシュドライブおよび SD カード管理スイート

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**USB フラッシュドライブと SD カードの全ライフサイクルを管理するデスクトップユーティリティ —— 診断、ファームウェアレベルの修理、データ復元、安全な消去。**

> Windows 10/11 専用 · Python 3.11+ · CustomTkinter GUI · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2。低レベルのディスク操作には管理者権限が必要です。

## 機能

- **偽容量検出** —— 容量を偽って報告するドライブを特定
- **速度テスト** —— シーケンシャル読み取り/書き込みのスループット測定
- **エラースキャンと CRC ツール** —— 不良ブロック検出、CHKDSK、フォーマット、ゼロフィル
- **USB 記述子の読み取り** —— デバイスの完全な列挙（ChipGenius の無料代替）
- **ファームウェア修理/書き込み**、主要コントローラー対応：Phison (PS2251, PS2303)、Alcor Micro (AU6987–AU6989)、Silicon Motion/SMI (SM3257, SM3267, SM328x)、Chipsbank (CBM2096, CBM2098, CBM2198)；量産 (MP) ツールのダウンロード：Phison MPALL、AlcorMP、SMI MPTool、Chipsbank MPTool、Realtek MPTool、ENE UT165 MPTool
- **SD カードの実容量ロック** —— 実容量のみのパーティションを作成
- **データ復元** —— 削除/紛失したファイルの復元
- **安全な消去** —— 取り消し不可能なデータ破壊
- **多言語 GUI** —— 10 言語、ダーク/ライトテーマ、PDF / HTML / JSON レポートエクスポート

## インストールとクイックスタート

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

または `install.bat`（依存関係のインストール）または `run.bat`（仮想環境を作成して起動）を実行。ポータブル exe のビルドは `python build.py --all`。

## 使い方

1. **管理者として**アプリを起動。
2. USB ドライブまたは SD カードを挿入。
3. サイドバーでデバイスを選択。
4. タブを切り替え：情報 · 容量テスト · 速度 · エラー · CRC · 修理 · 復元 · 消去 · レポート · 設定。

## 警告

このツールは低レベルのディスク操作を行います。**消去・修理・ファームウェア機能はデータを完全に破壊する可能性があります。** 自分のドライブでのみ使用し、**事前に必ずデータをバックアップ**してください。自己責任でご使用ください。

## ライセンス

MIT —— [LICENSE](LICENSE) を参照。
