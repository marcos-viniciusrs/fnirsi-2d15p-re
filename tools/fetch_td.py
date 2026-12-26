"""Download público opcional por clique em perfil temporário, sem autenticação.
Não instala nem executa TD. Só requer Selenium + ChromeDriver se precisar baixar o pacote."""
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, sys, shutil
folder=Path("vendor/downloads").resolve()
file=sys.argv[1] if len(sys.argv)>1 else 'TD_RELEASE_March2020_r4.6.4_RHEL.zip'
assert file in ('TD_RELEASE_March2020_r4.6.4_RHEL.zip','TD_5.0.3_28716_NL_Linux.zip')
if (folder/file).exists():raise SystemExit('Já disponível')
opt=webdriver.ChromeOptions()
opt.binary_location=shutil.which("chromium")
opt.add_argument('--headless')
opt.add_argument('--disable-dev-shm-usage')
opt.add_experimental_option("prefs",{"download.default_directory":str(folder),"download.prompt_for_download":False})
url='https://dl.sipeed.com/shareURL/TANG/'+('Primer' if 'March' in file else 'Premier')+'/IDE'
print(url, file,flush=True)
with webdriver.Chrome(service=Service(shutil.which("chromedriver")),options=opt) as w:
    w.set_page_load_timeout(50)
    w.get(url)
    try:
        link=WebDriverWait(w,30).until(lambda x:x.find_element(By.PARTIAL_LINK_TEXT,file))
        link.click()
        for i in range(300):
            if (folder/file).is_file():print('download:',(folder/file).stat().st_size);break
            if i==20 and not list(folder.glob('*.crdownload')):raise RuntimeError("Download did not start")
            time.sleep(1)
        else:raise RuntimeError('Timeout')
    except Exception:
        print(w.title,w.find_element(By.TAG_NAME,"body").text[:450]);raise
