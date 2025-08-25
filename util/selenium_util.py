import logging
import os

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    ElementClickInterceptedException, 
    NoSuchElementException, 
    ElementNotInteractableException,
    TimeoutException
)
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.remote.webdriver import WebDriver
from typing import Optional
from time import sleep
import time

from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains


# Configuring logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_chrome_driver(url: str, storage_path: Optional[str] = None) -> Optional[WebDriver]:
    """
    Initializes a Chrome WebDriver instance with specified options, opens the given URL, and returns the driver.

    Args:
        url (str): The URL to open in the browser.
        storage_path (Optional[str], optional): The directory where files should be downloaded. Defaults to None.

    Returns:
        Optional[WebDriver]: The initialized WebDriver instance, or None if an error occurred.
    """
    logging.info("Initializing Chrome driver")

    try:
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.5735.198 Safari/537.36 Edg/95.0.1020.30"
        
        chrome_options = webdriver.ChromeOptions()
        # chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920x1080")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument(f"user-agent={user_agent}")
        #chrome_options.add_argument(f"--unsafely-treat-insecure-origin-as-secure={url}") # Descomente para download de paginas sem certificado de seguranca

        # if storage_path:
        #     prefs = {
        #         "download.default_directory": storage_path
        #     }
        #     chrome_options.add_experimental_option("prefs", prefs)
        if storage_path:
            prefs = {
                "download.default_directory": os.path.abspath(storage_path),
                "download.prompt_for_download": False,
                "directory_upgrade": True,
                "safebrowsing.enabled": True,
                "profile.default_content_setting_values.automatic_downloads": 1  # <- ESSENCIAL para baixar multiplos arquivos
            }
            chrome_options.add_experimental_option("prefs", prefs)



        driver = webdriver.Chrome(options=chrome_options)
        driver.get(url)
        driver.implicitly_wait(8)

        logging.info("Chrome driver initialized successfully")
        return driver
    
    except Exception as e:
        logging.error(f"Error initializing Chrome driver: {str(e)}")
        return None
    

def try_click(element: WebElement, max_sleep_time: int = 6) -> None:
    """
    Attempts to click on a WebElement with retry logic. If the click is intercepted or the element is not interactable,
    it retries a specified number of times with increasing wait times between attempts.

    Args:
        element (WebElement): The element to click.
        max_sleep_time (int, optional): The maximum amount of time (in seconds) to wait between retries. Defaults to 6 seconds.

    Returns:
        None: The function returns nothing, as it is intended to perform an action (click).
    """
    sleep_time = 0.5
    attempts = 0
    
    while attempts < max_sleep_time:
        try:
            logging.info(f"Attempting to click on element: {element}")
            element.click()
            logging.info("Element clicked successfully.")
            break
        
        except (ElementClickInterceptedException, ElementNotInteractableException) as e:
            logging.warning(f"Click intercepted or element not interactable. Retrying... (Attempt {attempts + 1}/{max_sleep_time})")
            sleep(sleep_time)
            sleep_time = min(sleep_time * 2, max_sleep_time)  # Exponential backoff, capped at `max_sleep_time`
            attempts += 1
    
    else:
        logging.error(f"Failed to click on element after {max_sleep_time} attempts.")
        raise Exception(f"Failed to click on element: {element}")


def try_find_element(
    driver: WebDriver, 
    by_param: str, 
    by_option: By = By.XPATH, 
    max_retries: int = 5
) -> Optional[WebElement]:
    """
    Attempts to find an element using the given parameters and retries up to a specified number of times.
    
    Args:
        driver (WebDriver): The Selenium WebDriver instance.
        by_param (str): The locator value (e.g., XPath, CSS selector).
        by_option (By, optional): The method to locate the element (e.g., By.XPATH, By.CSS_SELECTOR). Defaults to By.XPATH.
        max_retries (int, optional): Maximum number of retry attempts if the element is not found. Defaults to 5.
    
    Returns:
        Optional[WebElement]: The found Selenium WebElement or None if the element was not found after retries.
    """
    sleep_time = 0.5
    attempts = 0
    
    while attempts < max_retries:
        try:
            logging.info(f"Attempting to find element by {by_option} with value '{by_param}' (Attempt {attempts+1}/{max_retries})")
            element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((by_option, by_param))
            )
            logging.info(f"Element found: {element}")
            return element
        
        except NoSuchElementException as e:
            logging.warning(f"Element not found by {by_option} with value '{by_param}'. Retrying...")
            sleep(sleep_time)
            sleep_time = min(2 ** attempts, 10)  # Exponential backoff
            attempts += 1
        
        except TimeoutException as e:
            logging.error(f"Timeout waiting for element by {by_option} with value '{by_param}'")
            break

    logging.error(f"Failed to find element by {by_option} with value '{by_param}' after {max_retries} attempts.")
    return None

def try_find_element_by_content(driver, tag: str, text_value: str, max_retries: int = 5):
    """
    Finds an element based on its inner text content instead of a fixed XPath.

    Args:
        driver (WebDriver): Selenium WebDriver instance.
        tag (str): HTML tag to search for (e.g., 'button', 'span', 'a').
        text_value (str): Inner text of the element.
        max_retries (int): Number of retries if element is not found.

    Returns:
        WebElement or None
    """
    sleep_time = 0.5
    attempts = 0

    while attempts < max_retries:
        try:
            logging.info(f"Searching for element <{tag}> with text '{text_value}' (Attempt {attempts + 1}/{max_retries})")
            elements = driver.find_elements(By.TAG_NAME, tag)

            for element in elements:
                if text_value in element.text.strip():
                    logging.info(f"Found element with text: {text_value}")
                    return element

            logging.warning(f"Element <{tag}> with text '{text_value}' not found. Retrying...")
            time.sleep(sleep_time)
            sleep_time = min(2 ** attempts, 10)  # Exponential backoff
            attempts += 1
        
        except NoSuchElementException:
            logging.warning(f"Element <{tag}> with text '{text_value}' not found.")
            time.sleep(sleep_time)
            attempts += 1

    logging.error(f" Failed to find element <{tag}> with text '{text_value}' after {max_retries} attempts.")
    return None

def select_dropdown_option(driver, dropdown_label: str, option_text: str):
    """
    Opens a dropdown menu and selects an option by its text.
    
    Args:
        driver: Selenium WebDriver instance.
        dropdown_label (str): The visible label of the dropdown (e.g., "Mês", "Estado").
        option_text (str): The option to select (e.g., "TODOS", "SC").

    Returns:
        None
    """
    # Step 1: Open the dropdown
    dropdown_button = try_find_element_by_content(driver, "button", dropdown_label)
    if dropdown_button:
        try_click(dropdown_button)

    # Step 2: Select the option
    option = try_find_element_by_content(driver, "a", option_text)
    if option:
        try_click(option)

def create_storage_folder(base_dir="tmp", subfolder_name=None) -> str:
    """
    Cria a pasta base 'tmp' e, opcionalmente, uma subpasta específica dentro dela.

    Parâmetros:
    - base_dir (str): Pasta base onde os dados serão armazenados (default: 'tmp')
    - subfolder_name (str): Nome da subpasta dentro de tmp (ex: 'sisvan', 'caged', etc)

    Retorna:
    - Caminho absoluto da pasta criada
    """
    if not os.path.exists(base_dir):
        os.makedirs(base_dir)
        logging.info(f"Created base folder: {base_dir}")

    full_path = base_dir

    if subfolder_name:
        full_path = os.path.join(base_dir, subfolder_name)
        if not os.path.exists(full_path):
            os.makedirs(full_path)
            logging.info(f"Created subfolder: {full_path}")

    return full_path

def try_click_safe(driver, element, timeout=10, delay_between_clicks=2):
    """
    Tenta clicar em um elemento com:
    - Scroll até o elemento
    - Espera até ficar clicável
    - Fallback via JavaScript
    """
    try:
        logging.info("Scrolling to element before clicking.")
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", element)
        time.sleep(1)

        logging.info("Waiting for element to be clickable.")
        WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, element.get_attribute("xpath") or ".")))

        # Usa ActionChains
        ActionChains(driver).move_to_element(element).pause(1).click().perform()
        logging.info("Clicked element using ActionChains.")
        time.sleep(delay_between_clicks)

    except Exception as e:
        logging.warning(f"Failed to click via ActionChains: {e}. Trying JavaScript click...")
        try:
            driver.execute_script("arguments[0].click();", element)
            logging.info("Clicked element using JavaScript.")
            time.sleep(delay_between_clicks)
        except Exception as js_e:
            logging.error(f"Failed to click using JavaScript: {js_e}")
            raise
def wait_for_download_complete(directory: str, timeout: int = 300) -> str:
    """
    Espera um download ser concluído em um diretório específico.

    Monitora a pasta de downloads pela presença de um arquivo '.crdownload'.
    Assim que ele aparece, espera até que ele desapareça (o que significa que
    o download foi concluído e o arquivo renomeado).

    Args:
        directory (str): O caminho absoluto para a pasta de downloads.
        timeout (int): O tempo máximo em segundos para esperar pelo download.

    Returns:
        str: O caminho completo do arquivo baixado.

    Raises:
        Exception: Se o download não for concluído dentro do tempo limite.
    """
    start_time = time.time()
    download_in_progress = False
    
    logging.info(f"Aguardando download na pasta: {directory} (Timeout: {timeout}s)")
    
    while time.time() - start_time < timeout:
        files = os.listdir(directory)
        crdownload_files = [f for f in files if f.endswith('.crdownload')]

        if not download_in_progress and crdownload_files:
            logging.info(f"Download iniciado: {crdownload_files[0]}")
            download_in_progress = True

        # Se o download estava em progresso e não há mais arquivos .crdownload, ele terminou
        if download_in_progress and not crdownload_files:
            # Encontra o arquivo mais recente que não é temporário
            time.sleep(1) # Pequena pausa para garantir que o sistema de arquivos atualize
            final_files = [os.path.join(directory, f) for f in os.listdir(directory)]
            if not final_files:
                continue

            latest_file = max(final_files, key=os.path.getmtime)
            logging.info(f"Download concluído com sucesso. Arquivo salvo em: {latest_file}")
            return latest_file
            
        time.sleep(1)  # Espera 1 segundo antes de verificar novamente

    raise Exception(f"Download não concluído no tempo limite de {timeout} segundos.")