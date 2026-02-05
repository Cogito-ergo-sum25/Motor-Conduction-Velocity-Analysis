import serial
import time
import tkinter as tk
from tkinter import messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# --- 1. Configuración de Comunicación Serial ---
PORT = 'COM4'# ¡CAMBIA ESTO! Puerto serial de tu ESP32
BAUD_RATE = 115200

# --- 2. Variables Globales ---
adquiriendo = False
MAX_SAMPLES = 500  # Ventana de datos a mostrar
data_tens = np.zeros(MAX_SAMPLES)
data_emg = np.zeros(MAX_SAMPLES)
tiempo_muestreo_ms = 1  # DEBE COINCIDIR con el delay() del ESP32 (e.g., 1ms -> 1000 Hz)
FRECUENCIA_MUESTREO = 1000 / tiempo_muestreo_ms 

SIMULATION_MODE = False
ser = None

# Inicialización de variables para Matplotlib/Tkinter
line_tens = None
line_emg = None
ax = None
canvas = None
root = None
btn_iniciar = None
label_resultado = None
entry_distancia = None
entry_tiempo_adquisicion = None 

# --- CONSTANTES DE DETECCIÓN (Umbrales) ---
UMBRAL_TENS = 50
UMBRAL_EMG = 700


# --- 3. Inicialización Serial (con Simulación) ---
try:
    ser = serial.Serial(PORT, BAUD_RATE, timeout=0.1)
    print(f"Conexión serial establecida en {PORT} a {BAUD_RATE} bps.")
except serial.SerialException:
    SIMULATION_MODE = True
    print("⚠️ No se pudo conectar al ESP32. Ejecutando en MODO SIMULACIÓN.")
    
    # --- Datos de Simulación de Punto Único ---
    SIM_PULSE_POS = 100
    SIM_LATENCIA_MS = 25# Latencia simulada: 25 ms
    
    # Cálculo de posición
    SIM_LATENCIA_SAMPLES = int(SIM_LATENCIA_MS / tiempo_muestreo_ms)
    SIM_EMG_POS = SIM_PULSE_POS + SIM_LATENCIA_SAMPLES
    
    # Generación de Datos Base
    ruido_tens = np.random.normal(loc=100, scale=50, size=MAX_SAMPLES)
    ruido_emg = np.random.normal(loc=2048, scale=100, size=MAX_SAMPLES) 
    
    SIM_DATA_TENS = ruido_tens.copy()
    SIM_DATA_EMG = ruido_emg.copy()
    
    # Aplicar pulsos (TENS)
    SIM_DATA_TENS[SIM_PULSE_POS:SIM_PULSE_POS+5] = 4000
    
    # Aplicar respuesta EMG 
    amplitud_emg = 1000
    SIM_DATA_EMG[SIM_EMG_POS:SIM_EMG_POS+10] = 2048 + amplitud_emg 
    
    SIM_DATA_TENS = SIM_DATA_TENS.astype(int)
    SIM_DATA_EMG = SIM_DATA_EMG.astype(int)


# --- 4. Funciones de Adquisición y Control ---

def leer_datos():
    """Lee una línea del serial o simula los datos."""
    global data_tens, data_emg
    
    if SIMULATION_MODE:
        if np.all(data_tens == 0):
             # Solo cargamos la data simulada al inicio de la adquisición
             data_tens = SIM_DATA_TENS.copy()
             data_emg = SIM_DATA_EMG.copy()
        return True

    else: 
        # Modo Lectura Serial Real
        try:
            line = ser.readline().decode('utf-8').strip()
            if line:
                values = line.split(',')
                if len(values) == 2:
                    tens = int(values[0])
                    emg = int(values[1])
    
                    data_tens = np.roll(data_tens, -1); data_tens[-1] = tens
                    data_emg = np.roll(data_emg, -1); data_emg[-1] = emg
                    return True
        except Exception:
            pass
        return False

def adquirir_datos():
    """Bucle principal de adquisición controlada por la variable 'adquiriendo'."""
    global adquiriendo
    if adquiriendo:
        if leer_datos():
            line_tens.set_ydata(data_tens)
            line_emg.set_ydata(data_emg)
            ax.relim()
            canvas.draw_idle()
            
        root.after(tiempo_muestreo_ms, adquirir_datos)

def detener_adquisicion():
    """Detiene la adquisición."""
    global adquiriendo
    adquiriendo = False
    btn_iniciar.config(state=tk.NORMAL)
    messagebox.showinfo("Adquisición", "Adquisición finalizada.")

def iniciar_adquisicion():
    """Función que se llama al presionar el botón de inicio."""
    global adquiriendo, data_tens, data_emg
    
    # Obtener el tiempo de adquisición del Entry
    try:
        adq_time_s = float(entry_tiempo_adquisicion.get())
        if adq_time_s <= 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Error", "Tiempo de adquisición no válido. Use un número positivo.")
        return
    
    tiempo_adquisicion_ms = int(adq_time_s * 1000)
    
    # Reset de datos y visualización
    data_tens.fill(0); data_emg.fill(0)
    for line in ax.lines:
        if line.get_label().startswith('Detección'): line.remove()
    ax.legend(); canvas.draw_idle()
    
    adquiriendo = True
    btn_iniciar.config(state=tk.DISABLED)
    
    adquirir_datos()
    
    # Programar el fin de la adquisición
    root.after(tiempo_adquisicion_ms, detener_adquisicion)


# --- 5. Función de Latencia y Cálculo (Punto Único) ---

def calcular_vc():
    """Realiza el cálculo de Latencia y Velocidad de Conducción (Método de Punto Único)."""
    
    # 1. Validación de Distancia
    try:
        distancia_mm = float(entry_distancia.get())
    except ValueError:
        label_resultado.config(text="ERROR: Ingrese una distancia válida.", bg='red')
        return

    if distancia_mm <= 0:
        label_resultado.config(text="ERROR: La distancia debe ser positiva.", bg='red')
        return
    
    # Limpiar detecciones anteriores
    for line in ax.lines:
        if line.get_label().startswith('Detección'): line.remove()

    
    # === PASO A: Detección del Inicio del TENS (Estímulo) ===
    indices_tens = np.where(data_tens > UMBRAL_TENS)[0]
    if len(indices_tens) == 0:
        messagebox.showwarning("Cálculo", f"No se detectó el impulso TENS (Umbral > {UMBRAL_TENS}).")
        return

    idx_inicio_tens = indices_tens[0]
    ax.axvline(idx_inicio_tens, color='blue', linestyle='--', label='Detección TENS Inicio')

    
    # === PASO B: Detección del Inicio del EMG (Respuesta) ===
    margen_post_tens = idx_inicio_tens + 5 
    indices_emg_relativo = np.where(data_emg[margen_post_tens:] > UMBRAL_EMG)[0]
    
    if len(indices_emg_relativo) == 0:
        messagebox.showwarning("Cálculo", f"No se detectó la respuesta EMG (Umbral > {UMBRAL_EMG}).")
        return
    
    idx_inicio_emg = margen_post_tens + indices_emg_relativo[0]

    ax.axvline(idx_inicio_emg, color='red', linestyle='--', label='Detección EMG Inicio')
    ax.legend(loc='upper right')
    canvas.draw_idle()


    # === PASO C: Cálculo de Latencia y VC ===
    
    latencia_muestras = idx_inicio_emg - idx_inicio_tens
    if latencia_muestras <= 0:
        messagebox.showwarning("Cálculo", "Latencia no válida. Revise los datos.")
        return
        
    latencia_ms = latencia_muestras * tiempo_muestreo_ms
    
    # VC = Distancia Total / Latencia Total
    # VC (mm/ms) = VC (m/s)
    velocidad_ms = (distancia_mm*10 / latencia_ms) *2
    velocidad_ms_redondeada = round(velocidad_ms, 2)
    
    # Mostrar resultados
    resultado = (
        f"--- RESULTADO PUNTO ÚNICO ---\n"
        f"Latencia Total: {latencia_ms:.2f} ms\n"
        f"Distancia Total: {distancia_mm} mm\n"
        f"VC (Velocidad de Conducción): {velocidad_ms_redondeada} m/s"
    )
    label_resultado.config(text=resultado, bg='lightgreen')
    
# --- 6. Configuración de la Interfaz Gráfica (Tkinter) ---

root = tk.Tk()
root.title("Monitor de Velocidad de Conducción Nerviosa (Punto Único)")

main_frame = tk.Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# --- Gráfica (Lado Izquierdo) ---
fig = Figure(figsize=(8, 6), dpi=100)
ax = fig.add_subplot(111)
ax.set_title("Impulso TENS (Azul) y Respuesta EMG (Rojo)")
ax.set_xlabel(f"Muestras (Tiempo - @{FRECUENCIA_MUESTREO} Hz)")
ax.set_ylabel("Valor ADC (0-4095)")
ax.grid(True)
ax.set_xlim(350, MAX_SAMPLES) # Punto 2 resuelto: Se ven todas las 500 muestras

line_tens, = ax.plot(data_tens, label='Impulso (TENS)', color='blue')
line_emg, = ax.plot(data_emg, label='Respuesta (EMG)', color='red')

ax.axhline(UMBRAL_TENS, color='blue', linestyle=':', linewidth=1, label=f'Umbral TENS ({UMBRAL_TENS})')
ax.axhline(UMBRAL_EMG, color='red', linestyle=':', linewidth=1, label=f'Umbral EMG ({UMBRAL_EMG})')

ax.legend(loc='upper right')
ax.set_ylim(0, 4095)

canvas = FigureCanvasTkAgg(fig, master=main_frame)
canvas_widget = canvas.get_tk_widget()
canvas_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)

# --- Panel de Control (Lado Derecho) ---
control_frame = tk.Frame(main_frame, width=300)
control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10)

tk.Label(control_frame, text="⚙️ CONTROL PUNTO ÚNICO", font=('Arial', 14, 'bold')).pack(pady=10)

# 1. Tiempo de Adquisición
tk.Label(control_frame, text="Tiempo de Adquisición (seg):", anchor='w').pack(fill='x', pady=(10, 0))
entry_tiempo_adquisicion = tk.Entry(control_frame)
entry_tiempo_adquisicion.insert(0, "5.0") # 5 segundos por defecto
entry_tiempo_adquisicion.pack(fill='x', pady=5)

# 2. Distancia Total (No segmental)
tk.Label(control_frame, text="Distancia Total (mm):", anchor='w').pack(fill='x', pady=(10, 0))
entry_distancia = tk.Entry(control_frame)
entry_distancia.insert(0, "150.0") # Distancia Total por defecto (150 mm)
entry_distancia.pack(fill='x', pady=5)

# 3. Botón de Adquisición
btn_iniciar = tk.Button(control_frame, text="▶️ ADQUIRIR MUESTRA", command=iniciar_adquisicion, 
                        bg='green', fg='white', font=('Arial', 10, 'bold'))
btn_iniciar.pack(fill='x', pady=15)


# 4. Cálculo Final
btn_calcular = tk.Button(control_frame, text="🧮 CALCULAR VC", command=calcular_vc, 
                         bg='#007BFF', fg='white', font=('Arial', 10, 'bold'))
btn_calcular.pack(fill='x', pady=15)

# 5. Resultado
tk.Label(control_frame, text="RESULTADO:", font=('Arial', 12, 'bold')).pack(pady=(20, 5))
label_resultado = tk.Label(control_frame, text="Estado: Listo para adquirir.", justify=tk.LEFT, 
                           bg='lightyellow', relief=tk.SUNKEN, padx=5, pady=5)
label_resultado.pack(fill='x', pady=5)


# --- 7. Bucle Principal y Cierre ---
try:
    root.mainloop()
except Exception as e:
    print(f"Error en la aplicación: {e}")
finally:
    if ser is not None and ser.isOpen():
        ser.close()
        print("Puerto serial cerrado.")