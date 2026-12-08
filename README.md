# Vision Motion

## 1. 概要

Vision Motion は、Webカメラ映像から人体の姿勢を推定し、その情報を3Dアバターへ反映するモーションキャプチャアプリケーションです。

人体の姿勢推定には MediaPipe Pose、3D表示には Three.js と three-vrm を使用します。読み込んだ VRM 1.0 モデルをカメラ映像に合わせて動かし、取得したモーションを JSON 形式および BVH 形式で保存できます。

本プロジェクトは、人体姿勢推定、3Dアバター制御、モーションデータの記録・再生という一連の処理を、一般的な Windows PC 上で実行することを目的としています。

## 2. 主な機能

| 機能 | 説明 |
|---|---|
| VRMモデル読み込み | 起動後に VRM 1.0 ファイルを選択して表示 |
| Webカメラ入力 | PCに接続されたWebカメラの映像を取得 |
| 人体姿勢推定 | MediaPipe Pose により人体のランドマークを推定 |
| アバター制御 | 推定した姿勢情報をVRMアバターに反映 |
| モーション記録 | カメラから取得した姿勢データを記録 |
| モーション保存 | 1回の記録をJSON形式とBVH形式で出力 |
| モーション再生 | 保存したJSONデータを読み込み、アバター上で再生 |

### 対応範囲

本バージョンは、Webカメラによる人体姿勢推定と VRM 1.0 モデルの利用に機能を絞っています。

画面範囲入力、顔表情の推定、PyTorchによる動作分類、VRM以外の3Dモデル形式には対応していません。

## 3. 動作環境

- OS：Windows 10 / 11（64bit）
- Python：3.12（64bit）
- Webカメラ
- Webブラウザ：Google Chrome または Microsoft Edge
- 初回セットアップ時のインターネット接続

PythonパッケージはローカルPC上で実行します。ブラウザ上の3D表示に使用する Three.js と three-vrm は CDN から読み込むため、3D表示時にもインターネット接続が必要です。

## 4. ディレクトリ構成

```text
VisionMotion/
├─ main.py                    # アプリケーション起動・API・カメラ制御
├─ config.py                  # ポート番号、カメラ解像度、保存先などの設定
├─ download_models.py         # 姿勢推定モデルのダウンロード
├─ requirements.txt           # Python依存パッケージ一覧
├─ README.md                  # 本ドキュメント
│
├─ recognition/
│  ├─ __init__.py
│  └─ pose.py                 # MediaPipe Poseによる姿勢推定
│
├─ avatar/
│  ├─ __init__.py
│  └─ retargeting.py          # アバターへの姿勢反映に関する処理
│
├─ motion/
│  ├─ __init__.py
│  ├─ recorder.py             # モーション記録処理
│  ├─ json_exporter.py        # JSON形式の保存・読み込み
│  └─ bvh_exporter.py         # BVH形式への変換・出力
│
├─ ui/
│  ├─ index.html              # アプリ画面のHTML
│  ├─ app.js                  # Three.js・VRM表示・画面操作
│  └─ style.css               # 画面デザイン
│
├─ models/
│  └─ pose_landmarker_lite.task  # ダウンロードされる姿勢推定モデル
│
├─ VRMs/                      # 使用可能なVRM形式の3Dアバターモデル格納フォルダ（サンプルモデル付き）
│
├─ recordings/                # 記録したモーションの保存先
│
└─ tests/
   └─ test_formats.py         # 保存形式に関するテスト
```

### 主なファイルの役割

- `main.py`：Webサーバーを起動し、カメラ、姿勢推定、記録、再生の処理を管理します。
- `recognition/pose.py`：MediaPipe Poseを使用して、映像から人体ランドマークを取得します。
- `ui/app.js`：Three.jsで3D空間を作成し、VRMモデルの読み込みと姿勢反映を行います。
- `motion/json_exporter.py`：取得したフレーム情報をJSON形式で保存し、再生時に読み込みます。
- `motion/bvh_exporter.py`：取得した姿勢情報をBVH形式に変換します。
- `recordings/`：記録したモーションファイルを保存します。　※フォルダはファイル保存時に作成されます。

## 5. セットアップ（VS Code）

### 5.1 Python 3.12 の確認

VS Codeで `VisionMotion` フォルダーを開き、「ターミナル」→「新しいターミナル」からPowerShellを開きます。次を実行してください。

```powershell
py -3.12 --version
```

`Python 3.12.x` と表示されることを確認します。

Python 3.12 がインストールされていない場合は、以下の公式サイトからダウンロードしてインストールしてください。

[Python 3.12 公式ダウンロードページ](https://www.python.org/downloads/)

インストール時は、可能であれば `Add Python to PATH` にチェックを入れてください。

インストール後、もう一度 `py -3.12 --version` を実行し、Python 3.12.x と表示されることを確認してください。

なお、既存の別バージョンのPythonを削除する必要はありません。

### 5.2 仮想環境の作成（初回のみ）

```powershell
py -3.12 -m venv .venv
```

### 5.3 仮想環境の有効化

次の2行をPowerShellで実行します。

```powershell
$env:VIRTUAL_ENV = (Resolve-Path .\.venv).Path
$env:Path = "$env:VIRTUAL_ENV\Scripts;$env:Path"
```

有効化できたか、次のコマンドで確認します。

```powershell
python -c "import sys; print(sys.executable)"
```

表示されたパスの末尾が `.venv\Scripts\python.exe` なら成功です。`Activate.ps1` は実行しないため、PowerShellのスクリプト実行制限に影響されません。プロンプト先頭に `(.venv)` は表示されませんが、仮想環境は有効になっています。

### 5.4 必要パッケージのインストール

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 5.5 姿勢推定モデルの取得

```powershell
python download_models.py
```

`.venv` の作成とパッケージのインストールは初回だけで構いません。VS Codeで新しいターミナルを開いたときは、5.3の有効化コマンドを再度実行してください。

Windowsのアプリケーション制御ポリシーなどにより、Python本体やインストール処理がブロックされる場合があります。その場合は、学校やパソコンの管理者に確認してください。

## 6. 起動と基本操作

### 6.1 アプリケーションの起動

VS Codeで新しいPowerShellターミナルを開いた場合は、最初にプロジェクトフォルダーで次の2行を実行します。

```powershell
$env:VIRTUAL_ENV = (Resolve-Path .\.venv).Path
$env:Path = "$env:VIRTUAL_ENV\Scripts;$env:Path"
```

続けてアプリを起動します。

```powershell
python main.py
```

ブラウザが自動で開かない場合は、次のURLへアクセスしてください。

`http://127.0.0.1:8765`

### 6.2 モーションキャプチャ

1. 「VRMを読み込む」を押し、使用する `.vrm` ファイルを選択します。
2. 「Webカメラ開始」を押します。
3. カメラ映像が表示され、人体が認識されていることを確認します。
4. 頭から足までが映る位置に立ち、アバターの動きを確認します。
5. 「記録開始」を押して動作を行います。
6. 「停止・保存」を押すと、記録データが `recordings/` に保存されます。
7. 保存モーションの一覧を更新し、再生するJSONファイルを選択します。
8. 「再生」を押すと、保存されたモーションがアバターに再生されます。

### 6.3 終了方法

アプリケーションを起動したPowerShellに戻り、`Ctrl + C` を押します。

## 7. 保存データについて

1回の記録から、同じモーションを表すJSONファイルとBVHファイルをそれぞれ保存します。両ファイルは、保存日時を名称とした一つのフォルダ内にまとめて保存します。

### JSON形式

Vision Motion の内部保存・再生に使用するデータ形式です。フレームごとの時刻、姿勢推定結果、メタデータなどを保持します。アプリケーションでモーションを読み込んで再生する際に使用します。

### BVH形式

BVH（Biovision Hierarchy）は、関節階層とフレームごとの関節アニメーションを記述するモーションデータ形式です。対応ソフトウェアで読み込み、3Dキャラクターのアニメーション素材として利用できます。

JSONとBVHは用途が異なるため、両方を保存します。JSONは本アプリケーション内での再生・データ確認を主な目的とし、BVHは他の3D制作ソフトウェアでの利用を主な目的とします。

## 8. 精度と利用上の注意

- MediaPipe Poseは単眼カメラ映像から人体姿勢を推定します。カメラから直接取得できない奥行きや、身体の裏側に隠れた関節位置には推定誤差が生じます。
- 照明が暗い場合、身体の一部が画面外にある場合、腕や脚が胴体に重なっている場合は、推定精度が低下することがあります。
- VRMモデルごとに初期姿勢やボーン構造が異なるため、同じ入力でもモデルによって見え方が異なる場合があります。
- BVHは汎用的な骨格構造への変換結果です。Blenderなどで利用する際、モデル側の骨格との対応付けや回転・スケールの調整が必要になる場合があります。
- 本システムのモーションは、専用モーションキャプチャ機器による計測と同等の精度を保証するものではありません。

## 9. トラブルシューティング

### Pythonのバージョンが異なる

```powershell
python --version
```

Python 3.12.x が表示されることを確認してください。仮想環境が有効でない場合は、プロジェクトフォルダーで次の2行を実行します。

```powershell
$env:VIRTUAL_ENV = (Resolve-Path .\.venv).Path
$env:Path = "$env:VIRTUAL_ENV\Scripts;$env:Path"
```

### カメラが起動しない

- Zoom、Teams、Windowsカメラなど、カメラを使用している他のアプリケーションを終了します。
- Windowsの「設定」→「プライバシーとセキュリティ」→「カメラ」で、デスクトップアプリのカメラアクセスを許可します。
- 再度「Webカメラ開始」を押します。

### 姿勢推定モデルが見つからない

次を実行してください。

```powershell
python download_models.py
```

`models/pose_landmarker_lite.task` が存在することを確認します。

### VRMモデルが表示されない

- VRM 1.0形式のファイルを使用してください。
- ChromeまたはEdgeを使用してください。
- インターネット接続を確認してください。

## 10. テスト

プロジェクトフォルダーで次を実行します。

```powershell
python -m compileall -q .
python -m unittest discover -s tests -v
```

これらはPythonコードの構文と保存形式に関するテストです。Webカメラ、実際のVRMモデル、ブラウザ上の描画・動作については、使用するPCでの動作確認が必要です。

## 11. 使用技術

| 技術 | 用途 |
|---|---|
| Python | アプリケーションの制御 |
| OpenCV | Webカメラ映像の取得・画像処理 |
| MediaPipe Pose | 人体姿勢推定 |
| FastAPI | ローカルWebサーバー・API |
| Three.js | ブラウザ上の3D描画 |
| three-vrm | VRMモデルの読み込み・制御 |
| JSON | 姿勢データの保存・再生 |
| BVH | モーションデータの外部利用 |

---

**Vision Motion — Webカメラを利用したリアルタイム人体姿勢推定と3Dアバター制御**
