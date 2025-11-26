import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import requests

# Конфигурация
BACKEND_API_URL = "http://YOUR_MAIN_BACKEND_IP:8000/api/transcript"
BOT_NAME = "AI Scrum Master"

class GoogleMeetBot:
    def __init__(self):
        options = uc.ChromeOptions()
        # Разрешаем фейковые медиа-устройства, чтобы мит пустил без вопросов
        options.add_argument("--use-fake-ui-for-media-stream")
        options.add_argument("--disable-notifications")
        # options.add_argument("--headless") # ВАЖНО: Для Google Meet headless режим часто палится, лучше запускать Xvfb (виртуальный экран) в Docker
        
        self.driver = uc.Chrome(options=options)
        self.last_text = ""

    def join_meeting(self, url):
        self.driver.get(url)
        time.sleep(3) # Ждем прогрузки

        # 1. Отключаем микрофон и камеру (Ctrl+D, Ctrl+E - хоткеи могут меняться, надежнее кликать)
        # Находим кнопки по aria-label (примерный подход, классы меняются)
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                label = btn.get_attribute("aria-label")
                if label and ("microphone" in label.lower() or "camera" in label.lower()):
                    btn.click()
        except:
            pass
        
        # 2. Вводим имя
        try:
            name_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//input[@type='text']"))
            )
            name_input.clear()
            name_input.send_keys(BOT_NAME)
        except:
            print("Поле ввода имени не найдено (возможно, вы залогинены?)")

        # 3. Нажимаем 'Ask to join' или 'Join now'
        try:
            # Ищем кнопку по тексту (самый надежный способ для хакатона)
            join_btn = self.driver.find_element(By.XPATH, "//span[contains(text(), 'Join') or contains(text(), 'Ask to join')]/..")
            join_btn.click()
        except:
            print("Кнопка Join не найдена")

        print("Waiting to be admitted...")
        # Тут нужно ожидание, пока организатор пустит бота
        time.sleep(10) 
        
        # 4. Включаем субтитры
        self.turn_on_captions()

    def turn_on_captions(self):
        try:
            # Меню 'More options' -> 'Captions' или просто кнопка 'cc'
            # Часто работает хоткей "c" если фокус на окне
            body = self.driver.find_element(By.TAG_NAME, "body")
            body.send_keys("c") 
            print("Captions enabled via hotkey")
        except Exception as e:
            print(f"Error enabling captions: {e}")

    def send_chat_message(self, message):
        """Отправка вопроса в чат встречи"""
        try:
            # Открыть чат (хоткей)
            body = self.driver.find_element(By.TAG_NAME, "body")
            # Хоткей для чата в Meet
            # body.send_keys(Keys.COMMAND, Keys.ALT, 'c') 
            
            # Или клик по иконке чата
            chat_btn = self.driver.find_element(By.XPATH, "//button[@aria-label='Chat with everyone']")
            chat_btn.click()
            time.sleep(1)
            
            # Ввод текста
            textarea = self.driver.find_element(By.TAG_NAME, "textarea")
            textarea.send_keys(message)
            textarea.send_keys(Keys.ENTER)
        except Exception as e:
            print(f"Could not send message: {e}")

    def listen_loop(self):
        """Бесконечный цикл чтения субтитров"""
        while True:
            try:
                # Поиск контейнера с субтитрами (классы меняются, используем структуру)
                # Обычно это div, который содержит текст и обновляется
                captions = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'a4cQT') or contains(@class, 'iTTPOb')]") 
                # ^ Классы выше - пример, нужно уточнить актуальные через DevTools перед демо!
                
                full_text = " ".join([c.text for c in captions])
                
                if full_text and full_text != self.last_text:
                    self.last_text = full_text
                    
                    # ОТПРАВКА НА ВАШ БЭКЕНД
                    payload = {
                        "text": full_text, 
                        "timestamp": time.time()
                    }
                    # requests.post(BACKEND_API_URL, json=payload)
                    print(f"New caption: {full_text}")
            except:
                pass
            time.sleep(1)

# Пример запуска
if __name__ == "__main__":
    bot = GoogleMeetBot()
    bot.join_meeting("https://meet.google.com/YOUR-MEETING-CODE")
    bot.listen_loop()
