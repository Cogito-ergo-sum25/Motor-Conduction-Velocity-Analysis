import serial
import time
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# --- 1. Configuración de Comunicación Serial ---
PORT = 'COM4'  # ¡CAMBIA ESTO! Puerto de tu ESP32
BAUD_RATE = 115200

# --- 2. Variables de Control y Datos ---
MAX_SAMPLES = 400  # Número de puntos a mostrar en la ventana
data_tens = np.zeros(MAX_SAMPLES)
data_emg = np.zeros(MAX_SAMPLES)
ADC_MAX = 1000     # Valor máximo del ADC de 12 bits del ESP32

SIMULATION_MODE = False
ser = None
simulation_counter = 0

# --- 3. Inicialización Serial (con Simulación) ---
try:
    ser = serial.Serial(PORT, BAUD_RATE, timeout=0.1)
    print(f"Conexión serial establecida en {PORT} a {BAUD_RATE} bps.")
    # Esperar a que el ESP32 se inicialice
    time.sleep(2) 
    ser.flushInput()
except serial.SerialException:
    SIMULATION_MODE = True
    print("⚠️ No se pudo conectar al ESP32. Ejecutando en MODO SIMULACIÓN de Ruido.")

# --- 4. Función de Lectura y Actualización (Core) ---

def read_and_update(frame):
    """
    Lee datos del serial o simula, y actualiza los arrays.
    Llamado repetidamente por FuncAnimation.
    """
    global data_tens, data_emg, simulation_counter
    
    tens = 0
    emg = 0

    if SIMULATION_MODE:
        # Simulación: Ruido de fondo + un pulso TENS/EMG ocasional
        tens = int(np.random.normal(50, 5)) # Ruido de TENS cerca de cero
        emg = int(np.random.normal(2048, 20)) # Ruido de EMG centrado en 2048 (mitad de ADC)

        # Simular un evento TENS y EMG cada 150 cuadros
        if simulation_counter % 150 == 0:
            # Simular TENS (pico alto)
            tens = 4000
        elif simulation_counter % 150 == 15:
            # Simular respuesta EMG retardada 15ms
            emg = int(2048 + 1000 * np.random.rand())
        
        simulation_counter += 1
        
    else:
        # Modo Serial Real
        try:
            line = ser.readline().decode('utf-8').strip()
            if line:
                values = line.split(',')
                if len(values) == 2:
                    tens = int(values[0])
                    emg = int(values[1])
        except Exception as e:
            # print(f"Error de lectura serial: {e}")
            pass

    # Actualizar arrays con el nuevo dato (FIFO)
    data_tens = np.roll(data_tens, -1)
    data_tens[-1] = tens

    data_emg = np.roll(data_emg, -1)
    data_emg[-1] = emg

    # Actualizar líneas de la gráfica
    line_tens.set_ydata(data_tens)
    line_emg.set_ydata(data_emg)

    return line_tens, line_emg

# --- 5. Configuración de la Gráfica ---

# Crear la figura y los subplots (uno para TENS, otro para EMG)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
fig.suptitle('Monitor de Señal en Tiempo Real (TENS y EMG)', fontsize=16)

# Subplot TENS
ax1.set_title("Impulso TENS (Pin 34)")
ax1.set_ylabel("Valor ADC (0-4095)")
ax1.set_ylim(0, ADC_MAX)
ax1.grid(True)
line_tens, = ax1.plot(data_tens, label='TENS', color='blue')

# Subplot EMG
ax2.set_title("Respuesta EMG (Pin 35)")
ax2.set_xlabel("Muestra de Tiempo")
ax2.set_ylabel("Valor ADC (0-4095)")
ax2.set_ylim(0, ADC_MAX)
ax2.grid(True)
line_emg, = ax2.plot(data_emg, label='EMG', color='red')

plt.tight_layout(rect=[0, 0.03, 1, 0.95]) # Ajuste para el título

# --- 6. Ejecución del Bucle de Animación ---

# Intervalo en milisegundos para actualizar la gráfica (debe ser coherente con el delay del ESP32)
# Si tu ESP32 usa delay(1), el intervalo debe ser 1ms. Usaremos 10ms por defecto.
ANI_INTERVAL_MS = 10 
ani = FuncAnimation(fig, read_and_update, interval=ANI_INTERVAL_MS, blit=True)

try:
    plt.show()
except KeyboardInterrupt:
    print("\nPrograma detenido por el usuario.")
finally:
    # Cierra el puerto serial solo si se abrió realmente
    if ser is not None and not SIMULATION_MODE:
        ser.close()
        print("Puerto serial cerrado.")