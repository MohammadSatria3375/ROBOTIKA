<div align="center">

# ESP32 Motor Controller

*Sistem Kendali Nirkabel IoT (Blynk + OTA) & Antarmuka Serial Lokal (Python)*

![Hardware](https://shields.io)
![Language](https://shields.io)
![GUI](https://shields.io)
![IoT Platform](https://shields.io)

</div>

---

## Ringkasan Proyek
Repositori ini berisi dokumentasi dan kode sumber pengembangan kendali aktuator (Motor DC dengan driver L298N) berbasis mikrokontroler ESP32. Tahapan pengerjaannya dirancang bertahap, mulai dari pengoperasian perangkat keras dasar hingga integrasi otomasi jarak jauh menggunakan Internet of Things (IoT).

Terdapat dua metode pengoperasian yang didukung oleh sistem ini:
* **Kendali Lokal (Local Control):** Pengoperasian langsung melalui aplikasi desktop berbasis Python menggunakan komunikasi Serial USB.
* **Kendali Nirkabel (Wireless Control):** Pengoperasian jarak jauh melalui platform Blynk yang dilengkapi fitur pewaktu hitung mundur non-blocking serta pembaruan firmware Over-The-Air (OTA).

---

## Susunan Direktori
Tahapan pengembangan dan pengujian dikelompokkan ke dalam beberapa folder sesuai urutan berikut:

* `/Setup` — Pengaturan awal papan mikrokontroler, pengujian jalur komunikasi Serial, serta pemetaan pin I/O.
* `/Basic` — Pengendalian dasar arah putaran motor (hidup/mati) dan pengaturan kecepatan menggunakan sinyal PWM statis dalam bahasa C++.
* `/Basic + Blynk` — Pengembangan kontrol ke jaringan nirkabel IoT dengan memanfaatkan pustaka `BlynkSimpleEsp32`.
* `/Timer + Blynk` — Penerapan otomasi motor menggunakan mekanisme hitung mundur dinamis secara asinkron (memanfaatkan fungsi `millis()`) agar koneksi jaringan tetap responsif.
* `/Timer + Blynk + OTA` — Penambahan fitur Over-The-Air (OTA) untuk mengunggah pembaruan firmware secara nirkabel lewat jaringan Wi-Fi lokal yang dilengkapi autentikasi.
* `/Python` — Pembuatan antarmuka grafis (GUI) berbasis desktop menggunakan `tkinter` dan `pyserial` untuk mengontrol motor secara langsung via koneksi kabel.

---

## Kebutuhan Sistem

### Perangkat Keras (Hardware)
* DOIT ESP32 DEVKIT V1
* Driver Motor L298N
* Motor DC 5V
* Breadboard & Kabel Jumper

### Perangkat Lunak (Software)
* **Editor / IDE:** Arduino IDE 2.x, Visual Studio Code
* **Pustaka C++:** `<WiFi.h>`, `<BlynkSimpleEsp32.h>`, `<ArduinoOTA.h>`
* **Pustaka Python:** `tkinter`, `pyserial`

---

<div align="center">

**Disusun oleh:**  
**M. Satria Putra W.**  
Program Studi Informatika — UPN "Veteran" Jawa Timur

</div>
