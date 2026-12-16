import os
import sys
import pandas as pd
import qrcode
import PySimpleGUI as sg
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
from pathlib import Path
import shutil

def add_margin(pil_img, top, right, bottom, left, color):
    width, height = pil_img.size
    new_width = width + right + left
    new_height = height + top + bottom
    result = Image.new(pil_img.mode, (new_width, new_height), color)
    result.paste(pil_img, (left, top))
    return result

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

#   get the QR code image height to adjust the name position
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
    img_add.save(os.path.join(output_dir, number +'_' + name + '.png'), quality=95)

def select_csv():
    sg.change_look_and_feel('Light Blue 2')
    layout = [[sg.Text('Data'),
               sg.InputText('(file path)', key='filepath'),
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
    # make the folder to put QR code if don't exist.
    new_path = "output"
    if not os.path.exists(new_path):
        os.mkdir(new_path)

    # get urls and name for csv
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

    # make QR code
    for number in range(int(len(df))):
        # 桁数に合わせて0埋め
        num = str(number).zfill(digits)
        qr_generator(num, df_name[number], df_url[number], output_dir=dir_name)  

    # ビューアーのHTMLファイルを出力先フォルダにコピー
    viewer_html = Path(__file__).resolve().parent / "QR.html"
    shutil.copy(viewer_html, folder / viewer_html.name)

    if len(sys.argv) == 1:
        if folder.is_dir():
            os.startfile(str(folder))
            sg.popup("QRコードの生成が完了しました", title="完了")
        else:
            raise FileNotFoundError(f"フォルダが見つかりません: {folder}")

if __name__ == '__main__':
    main()
