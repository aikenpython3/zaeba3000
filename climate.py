import os
import glob
import time
import gpiod

# Настройка пина для реле
RELAY_PIN = 17  # GPIO17

# Инициализация датчика DS18B20
os.system('modprobe w1-gpio')
os.system('modprobe w1-therm')

base_dir = '/sys/bus/w1/devices/'
try:
    device_folder = glob.glob(base_dir + '28*')[0]
    device_file = device_folder + '/w1_slave'
except IndexError:
    print("Ошибка: Датчик DS18B20 не найден!")
    print("Проверьте подключение датчика и включен ли 1-Wire интерфейс в raspi-config")
    exit(1)

def read_temp_raw():
    """Читает сырые данные из файла датчика"""
    with open(device_file, 'r') as f:
        lines = f.readlines()
    return lines

def read_temp():
    """Парсит температуру из данных"""
    lines = read_temp_raw()
    # Проверяем, что датчик передал верные данные (в конце строки есть YES)
    while lines[0].strip()[-3:] != 'YES':
        time.sleep(0.2)
        lines = read_temp_raw()
    # Ищем температуру в строке
    equals_pos = lines[1].find('t=')
    if equals_pos != -1:
        temp_string = lines[1][equals_pos+2:]
        temp_c = float(temp_string) / 1000.0  # Конвертируем в градусы Цельсия
        return temp_c

# Настройка GPIO с использованием libgpiod
chip = gpiod.Chip('gpiochip4')
relay_line = chip.get_line(RELAY_PIN)
relay_line.request(consumer="climate_control", type=gpiod.LINE_REQ_DIR_OUT)

try:
    print("Запуск системы климат-контроля...")
    print("Для выхода нажмите Ctrl+C")
    while True:
        temp = read_temp()
        print(f"Текущая температура: {temp:.2f} °C")

        # Логика управления
        if temp > 25 or temp < 15:
            print("Включение вентиляции")
            relay_line.set_value(1)  # Включаем реле
        else:
            print("Выключение вентиляции")
            relay_line.set_value(0)   # Выключаем реле

        time.sleep(5)  # Измеряем температуру каждые 5 секунд

except KeyboardInterrupt:
    print("Остановка программы пользователем")
finally:
    # Гарантированно выключаем реле
    relay_line.set_value(0)
    relay_line.release()