import os
import sys
import pandas as pd
import qrcode
import PySimpleGUI as sg
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
from pathlib import Path
import shutil
from html import escape
import mimetypes

# 画像ファイルのパスのリストを受け取り、HTMLファイルを生成する
def create_image_gallery(image_paths: list[Path], output_path: Path) -> None:
    # HTMLのimgタグを生成
    items = []
    for path in image_paths:
        mime_type, _ = mimetypes.guess_type(path.name)
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "application/octet-stream"

        name = escape(path.name)

        items.append(
            f'<figure>'
            f'<figcaption>{name}</figcaption>'
            f'<img src="{name}" alt="{name}">'
            f'</figure>'
        )

    # HTMLテンプレートを作成
    html_text = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>生成QR一覧</title>
  <style>
    body {{ font-family: sans-serif; }}
    .gallery {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
      gap: 16px;
    }}
    figure {{ 
      margin: 0; 
      border: 1px solid #999;
      padding: 3px;
    }}
    img {{
      width: 100%;
      object-fit: contain;
      background: #f3f3f3;
    }}
    figcaption {{ 
      overflow-wrap: anywhere;
      text-align: center;
      border-bottom: 1px solid #999;
      padding-bottom: 3px;
    }}
  </style>
</head>
<body>
  <h1>画像一覧</h1>
  <div class="gallery">
    {"".join(items)}
  </div>
</body>
</html>
"""

    output_path.write_text(html_text, encoding="utf-8")

# 余白追加
def add_margin(pil_img, top, right, bottom, left, color):
    width, height = pil_img.size
    new_width = width + right + left
    new_height = height + top + bottom
    result = Image.new(pil_img.mode, (new_width, new_height), color)
    result.paste(pil_img, (left, top))
    return result

# QRコード生成
def qr_generator(number,name,url,output_dir='output'):
    qr = qrcode.QRCode(
        version=2,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=9,
        border=4,
    )

    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert('L')

    # QRコード画像の高さを取得して、名前の位置を調整
    im_height = img.height
    if im_height <= 300:
        but_margin , draw_h = 50,  250
    elif im_height > 300 and im_height <= 350:
        but_margin , draw_h = 83,  283
    elif im_height > 350 and im_height <= 400:
        but_margin , draw_h = 117,  317
    else:
        but_margin , draw_h = 150, 350

    img_add = add_margin(img, -15, -15, but_margin, -15, '#ffffff')   
    draw = ImageDraw.Draw(img_add)

    font_path = 'C:\Windows\Fonts\meiryo.ttc' # Windows font path to use Japanese  
    font = ImageFont.truetype(font_path, 20)

    draw.text((15, draw_h), name, font=font, fill='#000000')      
    output_path = os.path.join(output_dir, number +'_' + name + '.png')
    img_add.save(output_path, quality=95)
    return Path(output_path)

def select_csv():
    sg.change_look_and_feel('Light Blue 2')
    layout = [[sg.Text('Data'),
               sg.InputText('input.csv', key='filepath'),
               sg.FilesBrowse('Select a file', target='filepath',
                              file_types=(('csv file', '.csv'),))],
              [sg.Submit(), sg.Cancel()]
              
              ]
    window = sg.Window('Charting', layout)
    while True:
        event, values = window.read()
        if event in ('Cancel', sg.WIN_CLOSED):
            return None
        if event == 'Submit':
            break
    window.close()
    filepath = values.get('filepath')
    if filepath == '(file path)':
        filepath = None

    return filepath

def main():
    # URLと名前のCSVファイルを指定する
    if sys.argv[1:]:
        csv_path = sys.argv[1]
    else:
        csv_path = select_csv()
    if csv_path is None:
        sg.popup("入力ファイルが選択されていません。", title="error")
        return
    if os.path.isfile(csv_path) is False:
        sg.popup("選択されたファイルが存在しません。", title="error")
        return

    df = pd.read_csv(csv_path)
    df_name = df['name']
    df_url = df['url']    

    # 対象データ個数の桁数算出
    digits = len(str(len(df)))

    # 出力先フォルダ名にタイムスタンプを付与
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dir_name = 'QR生成_' + timestamp
    folder = Path(dir_name)
    folder.mkdir(parents=True, exist_ok=True)

    # QRコードを生成して出力先フォルダに保存
    output_img_paths = []
    for number in range(int(len(df))):
        # 桁数に合わせて0埋め
        num = str(number).zfill(digits)
        output_path = qr_generator(num, df_name[number], df_url[number], output_dir=dir_name)
        output_img_paths.append(output_path)

    # ビューアーのHTMLファイルを出力先フォルダにコピー
    viewer_html = Path(__file__).resolve().parent / "QR.html"
    create_image_gallery(output_img_paths, folder / viewer_html.name)
    # shutil.copy(viewer_html, folder / viewer_html.name)

    if len(sys.argv) == 1:
        if folder.is_dir():
            os.startfile(str(folder))
            sg.popup("QRコードの生成が完了しました", title="完了")
        else:
            raise FileNotFoundError(f"フォルダが見つかりません: {folder}")

if __name__ == '__main__':
    main()
