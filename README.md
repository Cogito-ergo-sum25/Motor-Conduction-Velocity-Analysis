# EMG-Motor-Conduction-Velocity-Calculator

This project provides a specialized tool for calculating the **Motor Conduction Velocity (MCV)** using Electromyography (EMG) signals. It integrates signal acquisition via **ESP32** and a Python-based processing interface to measure nerve response latencies and compute conduction speed in real-time.

Developed at **UPIBI - Instituto Politécnico Nacional**, this system is designed to emulate clinical diagnostic procedures for evaluating peripheral nerve health.

### 🚀 Key Technical Features
* **Latency Measurement**: High-precision detection of the time delay between nerve stimulation and the resulting Muscle Action Potential (MAP).
* **Signal Conditioning**: 
    * **Full-Wave Rectification**: To better identify the onset of the muscle response.
    * **Envelope Detection**: Uses smoothing filters to clearly mark signal peaks for accurate latency calculation.
* **MCV Algorithm**: Interactive interface that allows inputting the distance between stimulation points (in mm) to calculate velocity ($V = d / \Delta t$).
* **Real-Time Visualization**: Synchronized plotting of raw EMG data and its envelope for precise visual inspection of the "M-wave".

### 📂 Repository Structure
* **/firmware**: ESP32 code (`adquisicion_emg_esp32.ino`) optimized for high-frequency sampling to capture fast nerve responses.
* **/software**: 
    * `interfaz_vc.py`: Main processing tool adapted for latency and velocity calculations.
    * `monitor_debugger.py`: Calibration tool for signal thresholding and noise reduction.
* **/docs**: Technical documentation (`P2_BIO_II.pdf`) covering the physiology of motor units and conduction theory.

### 🛠️ Hardware & Requirements
* **Microcontroller**: ESP32 (12-bit ADC resolution).
* **Bio-Amplifier**: Differential stage with high CMRR for clean EMG capture.
* **Software Stack**: Python 3.x (NumPy, SciPy, Matplotlib).

### ⚖️ License & Disclaimer
* **License**: This project is licensed under the **MIT License**.
* **Disclaimer**: This project is for **educational and research purposes only**. It is not a certified medical diagnostic tool.

---

### About the Author
**José Luis Valencia Rivera** *Biomedical Engineer | Software Developer* Specialized in physiological signal processing and medical instrumentation.

* **LinkedIn**: [linkedin.com/in/jose-luis-valencia-rivera](https://www.linkedin.com/in/jose-luis-valencia-rivera)
* **Email**: [valencia.rivera.jose.luis@gmail.com](mailto:valencia.rivera.jose.luis@gmail.com)
