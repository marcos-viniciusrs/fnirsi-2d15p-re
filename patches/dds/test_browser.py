from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
import tempfile
from editor import import_table,unpack,fw
with tempfile.TemporaryDirectory() as temp:
    options=webdriver.ChromeOptions()
    options.binary_location='/usr/bin/chromium'
    options.add_argument('--headless=new')
    options.add_argument('--disable-dev-shm-usage')
    options.add_experimental_option('prefs',{'download.default_directory':temp})
    with webdriver.Chrome(service=Service('/usr/bin/chromedriver'),options=options)as w:
        w.get(Path(__file__).with_name('editor.html').as_uri())
        def click(sel):w.find_element('id',sel).click()
        def values():return w.execute_script('return samples')
        assert values()==unpack(fw.read(fw.STOCK))
        click('generate')
        assert values()==unpack(fw.read(fw.ROOT/'builds/dds-13/pacote.zip'))
        click('csv')
        path=Path(temp)/'onda.csv'
        WebDriverWait(w,5).until(lambda w:path.exists())
        assert import_table(path)==values()
        click('restore')
        w.find_element('id','file').send_keys(str(path))
        WebDriverWait(w,5).until(lambda w:values()==import_table(path))
        click('undo')
        assert values()==unpack(fw.read(fw.STOCK))
        print('PASS Chromium, seno, harmônicas, exportação, importação e desfazer')
