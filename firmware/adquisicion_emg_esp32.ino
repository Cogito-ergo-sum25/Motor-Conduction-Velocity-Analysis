// --- Configuración para Velocidad de Conducción Nerviosa ---

// PINES ANALÓGICOS DEL ESP32
// El ESP32 tiene ADC de 12 bits (0-4095).
// Recomendación: Usar pines ADC2 (GPIO 2, 4, 12-15, 25-27) y ADC1 (GPIO 32-39).
// Nota: Si usas WiFi, evita los pines del ADC2. GPIO 34 y 35 son seguros.
const int TENS_PIN = 34; // GPIO 34 para la señal del TENS (impulso inicial)
const int EMG_PIN = 35;  // GPIO 35 para la señal del EMG (respuesta muscular)

// Variables para la lectura
int tensValue = 0;
int emgValue = 0;

void setup() {
  // Inicializa la comunicación serial. La alta velocidad es crucial para el muestreo rápido.
  Serial.begin(115200); 

  // --- Configuración del ADC (Mejora de Precisión) ---
  // El ESP32 tiene un ADC ruidoso. La siguiente configuración ayuda a mejorar la lectura:
  
  // Establece la resolución a 12 bits (0 a 4095) - Es el default, pero bueno especificar.
  analogReadResolution(12); 
  
  // Establece la atenuación a 11dB (rango completo de 0 a 3.3V)
  // Esto es vital si esperas picos altos del TENS o EMG.
  analogSetAttenuation(ADC_11db);
  
  Serial.println("ESP32 listo. Enviando datos TENS,EMG.");

  // --- AVISO IMPORTANTE DE HARDWARE ---
  // La señal TENS puede tener alto voltaje. Asegúrate de usar un divisor de voltaje
  // o circuito de acondicionamiento para atenuar la señal a un máximo de 3.3V
  // antes de conectarla al pin GPIO 34 del ESP32 para evitar dañarlo.
}

void loop() {
  // 1. Lee los valores analógicos de AMBOS canales
  // La lectura es secuencial, pero ocurre en el mismo ciclo de loop, es decir, con la misma base de tiempo.
  tensValue = analogRead(TENS_PIN);
  emgValue = analogRead(EMG_PIN);

  // 2. Envía los datos en formato CSV (Comma Separated Values): TENS,EMG
  // El formato debe coincidir exactamente con lo que espera el script Python.
  Serial.print(tensValue);
  Serial.print(",");
  Serial.println(emgValue); // 'println' añade el salto de línea para separar las muestras

  // 3. Control de la Frecuencia de Muestreo
  // Para capturar la onda M del EMG, necesitas una frecuencia ALTA (ej. 1000 Hz o más).
  // 1ms de delay -> 1000 muestras/segundo.
  // IMPORTANTE: Asegúrate de que el 'tiempo_muestreo_ms' en Python también sea 1.
  delay(1); 
}
