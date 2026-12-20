# Hand-Gestures-Recognition
Utilizasaun library hanesan mediapipe hodi detekta liman no gtts hodi koalia nia signifikadu. Prototype simples ida neebe inspira husi ASL recognition.

# Rekoñesimentu Jestura Liman neebe hasai Lian

Programa Python ne'ebe uza webcam atu rekoñese jestura liman, hatudu mensajen iha ekran, no toka lian.

Programa ne'e uza **MediaPipe** atu detekta liman, **OpenCV** ba kamera, **gTTS** atu kria lian, no **pygame** atu toka lian.

---

## 1. Jestura no mensajen

| Jestura | Oinsá halo | Mensajen |
|---|---|---|
| 🖐️ Liman nakloke | Loke limanfuan lima hotu | **Olaa!** |
| 👆 Indikador | Hasa'e indikador deit, taka polegar no limanfuan seluk | **Hau** |
| Forma L | Loke polegar no indikador, taka limanfuan seluk | **nia Naran** |
| Forma C | Halo kle'uk polegar, indikador no klaran hanesan letra C | **Charles** |
| 👍 Polegar | Polegar hatudu ba leten, taka limanfuan seluk | **Obrigadu** |
| 🖐️🖐️ Liman rua | Loke liman rua hotu iha tempu hanesan | **Absolute Cinema!** |

Ita bele uza liman karuk ka liman loos.

**Ezemplu:** halo jestura ida-ida tuir orden ne'e atu hato'o prezentasaun badak:

> Olaa! → Hau → nia Naran → Charles → Obrigadu

---

## 2. Buat ne'ebe presiza

* Komputador ho webcam no kolunas ka headphone
* Python **3.10 to'o 3.13**
* Internet ba dala primeiru

Download Python iha [python.org/downloads](https://www.python.org/downloads/). Bainhira instala iha Windows, hili **Add Python to PATH**.

Verifika versaun Python:

```bash
python --version
```

---

## 3. Instalasaun

**a. Tama ba pasta projetu**

Tau `gesture_recognition.py` no `requirements.txt` iha pasta ida deit, depois loke terminal iha pasta ne'e.

**b. Kria virtual environment** (la obriga, maibe di'ak atu uza)

```bash
python -m venv .venv
```

**c. Ativa virtual environment**

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

Se PowerShell la husik ativa, hala'o uluk komandu ne'e, depois koko fali:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

Mac ka Linux:

```bash
source .venv/bin/activate
```

**d. Instala libraria sira**

```bash
pip install -r requirements.txt
```

---

## 4. Hala'o programa

```bash
python gesture_recognition.py
```

Hanehan **ESC** iha janela kamera atu sai.

Iha dala primeiru, programa sei download modelu liman (8 MB) no kria arkivu lian sira. Depois ne'e, programa bele la'o **offline**.

---

## 5. Oinsá programa la'o

* Kaer metin jestura to'o mensajen mosu. **Olaa!** presiza tempu naruk liu uitoan, atu ita iha tempu hasa'e liman daruak ba **Absolute Cinema!**
* Lian toka dala ida deit bainhira ita kaer hela jestura. Atu toka fali, hatuun liman no halo fali jestura.
* Jestura hanesan tenke hein segundu 3 molok toka fali.
* Se ita halo jestura barak lalais, lian sira toka tuir orden no la ko'a malu.

---

## 6. Uza ita-nia lian rasik iha Tetun

gTTS **la iha lian Tetun**, tan ne'e programa uza lian Indonéziu. Atu rona Tetun ho pronúnsia loos, grava ita-nia lian rasik:

1. Kria pasta naran `voice` iha pasta projetu.
2. Rai gravasaun sira ho naran tuir tabela ne'e:

| Mensajen | Naran arkivu |
|---|---|
| Olaa! | `olaa.mp3` |
| Hau | `hau.mp3` |
| nia Naran | `nia_naran.mp3` |
| Charles | `charles.mp3` |
| Obrigadu | `obrigadu.mp3` |
| Absolute Cinema! | `absolute_cinema.mp3` |

Bele uza mos formatu `.wav` ka `.ogg`. Se gravasaun ida la iha, programa uza lian husi gTTS ba mensajen ne'e.

---

## 7. Troka konfigurasaun

Loke `gesture_recognition.py` no troka valor sira iha parte leten:

| Naran | Valor | Funsaun |
|---|---|---|
| `CAMERA_INDEX` | `0` | Kamera ne'ebe uza. Koko `1` se iha kamera seluk |
| `gesture_messages` | | Mensajen ba kada jestura. Troka testu iha sorin **loos** deit |
| `TTS_LANG` | `"id"` | Lian ne'ebe gTTS uza |
| `GESTURE_COOLDOWN` | `3` | Segundu hira tenke hein molok toka fali jestura hanesan |
| `GESTURE_HOLD_FRAMES` | `5` | Frame hira tenke kaer metin jestura |

**Ezemplu:** atu troka naran "Charles" ba naran seluk:

```python
"CHARLES": "Maria",
```

Se iha ona gravasaun `voice/charles.mp3`, troka mos gravasaun ne'e.

---

## 8. Arkivu no pasta sira

| Naran | Saida mak ne'e |
|---|---|
| `gesture_recognition.py` | Kódigu prinsipál |
| `requirements.txt` | Lista libraria |
| `README.md` | Dokumentu ne'e |
| `hand_landmarker.task` | Modelu liman, download automátiku |
| `audio_cache/` | Lian husi gTTS, kria automátiku |
| `voice/` | Ita-nia gravasaun rasik (la obriga) |

---

## 9. Atu deteksaun sai di'ak liu

* Uza fatin ne'ebe naroman.
* Hili fundu ne'ebe simples.
* Hatudu liman tomak iha kamera nia oin.
* Keta book liman lalais liu.
* Ba **Charles**, halo kle'uk limanfuan sira loloos. Limanfuan ne'ebe loos la konta hanesan letra C.

---

## 10. Se iha problema

| Mensajen ka problema | Solusaun |
|---|---|
| `ModuleNotFoundError` | Ativa virtual environment, depois hala'o `pip install -r requirements.txt` |
| `Could not download the hand model` | Verifika internet. Se sei falla, download modelu iha browser husi link ne'ebe mosu iha terminal, no rai iha pasta projetu ho naran `hand_landmarker.task` |
| `Cannot open camera 0` | Taka aplikasaun seluk ne'ebe uza webcam, verifika lisensa kamera, ka troka `CAMERA_INDEX` |
| `Camera stopped sending frames` | Verifika kabu webcam, depois hala'o fali programa |
| `Could not prepare audio` | Liga internet dala ida atu gTTS bele kria lian |
| `Audio disabled, text only` | Verifika kolunas ka headphone. Programa sei la'o ho testu deit |

