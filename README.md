# Multi-Engine OCR

A Python-based OCR pipeline for extracting clean, structured text from PDFs and scanned documents.

The project provides multiple OCR engines so that documents can be processed using different approaches depending on document quality, layout complexity, and OCR requirements.

## Overview

Extracting text from PDFs is not always straightforward. Digital PDFs, scanned documents, noisy images, and complex layouts can require different processing strategies.

**Multi-Engine OCR** provides three processing modes:

* **Docling** — document-oriented OCR with support for structured content and tables.
* **PaddleOCR** — OCR focused on image-based and complex documents, with custom preprocessing.
* **Hybrid** — OpenCV-based image enhancement followed by Docling OCR for difficult or low-quality scans.

The extracted text is cleaned and normalized before being written to the output directory.

---

## Features

* **Multiple OCR engines** with selectable processing strategies
* **PDF and scanned-document text extraction**
* **OpenCV preprocessing** for noisy or low-quality documents
* **Automatic text cleanup** and normalization
* **Contact information detection** for resume-oriented documents
* **Table structure extraction** with the Docling engine
* **GPU acceleration support** when available
* **CPU fallback** for environments without GPU acceleration
* **Command-line interface** for straightforward document processing
* **JSON metadata output** for Docling processing

---

## OCR Engines

### 1. Docling

Engine name:

```text
docling
```

Built on [Docling](https://github.com/DS4SD/docling).

**Recommended for:**

* Digital PDFs
* High-quality scanned PDFs
* Structured documents
* Documents containing tables
* Documents where layout preservation is important

**Processing pipeline:**

```text
PDF
 ↓
Docling
 ↓
OCR + document structure analysis
 ↓
Markdown/text extraction
 ↓
Text cleanup
 ↓
TXT + metadata
```

The Docling engine enables table structure processing and exports the extracted document content into a clean text representation.

---

### 2. PaddleOCR

Engine name:

```text
paddle
```

Built on [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR).

**Recommended for:**

* Image-based documents
* Complex document layouts
* Multilingual OCR scenarios
* Documents requiring image preprocessing

The engine converts PDF pages into images and applies preprocessing before OCR.

**Processing includes:**

* PDF-to-image conversion
* Image resizing
* Grayscale conversion
* De-skewing
* Noise reduction
* Adaptive thresholding
* Morphological processing
* OCR
* Text-box-to-line reconstruction
* Text cleanup

---

### 3. Hybrid

Engine name:

```text
hybrid
```

The Hybrid engine combines **PyMuPDF, OpenCV, and Docling**.

**Processing pipeline:**

```text
PDF
 ↓
PyMuPDF
 ↓
Page rendering
 ↓
OpenCV preprocessing
 ├── Grayscale conversion
 ├── CLAHE enhancement
 ├── Adaptive thresholding
 ├── Denoising
 └── Sharpening
 ↓
Docling OCR
 ↓
Text cleanup
 ↓
TXT output
```

**Recommended for:**

* Low-quality scans
* Noisy documents
* Poor contrast
* Documents that produce weak results with standard OCR processing

---

## Project Structure

```text
Multi-Engine-OCR/
│
├── assets/
│   ├── docling.png
│   └── paddle.png
│
├── engines/
│   ├── __init__.py
│   ├── docling_engine.py
│   ├── paddle_engine.py
│   └── hybrid_engine.py
│
├── utils/
│   ├── __init__.py
│   └── text_processing.py
│
├── run.py
├── requirements.txt
├── README.md
└── .gitignore
```

### Main components

| File                 | Purpose                                       |
| -------------------- | --------------------------------------------- |
| `run.py`             | Command-line entry point and engine selection |
| `docling_engine.py`  | Docling-based PDF OCR                         |
| `paddle_engine.py`   | PaddleOCR-based image OCR                     |
| `hybrid_engine.py`   | OpenCV preprocessing + Docling OCR            |
| `text_processing.py` | OCR cleanup and text normalization            |
| `requirements.txt`   | Python dependencies                           |

---

## Installation

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Multi-Engine-OCR
```

### 2. Create a virtual environment

Creating a virtual environment is recommended to keep project dependencies isolated.

```bash
python -m venv .venv
```

Activate it on Windows Git Bash:

```bash
source .venv/Scripts/activate
```

On Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

> **Note:** PaddleOCR and some PDF/image-processing dependencies may require additional system-level installation depending on your operating system and selected OCR engine.

---

## Usage

The project is operated through `run.py`.

### Basic Docling OCR

Docling is the default engine:

```bash
python run.py path/to/document.pdf
```

Equivalent explicit command:

```bash
python run.py path/to/document.pdf --engine docling
```

### PaddleOCR

```bash
python run.py path/to/document.pdf --engine paddle
```

### Hybrid OCR

```bash
python run.py path/to/document.pdf --engine hybrid
```

### Specify an output directory

```bash
python run.py document.pdf --output my_results
```

### Force CPU processing

```bash
python run.py document.pdf --no-gpu
```

---

## Output

The application creates an output directory automatically.

For example, processing:

```text
resume.pdf
```

with Docling produces:

```text
output/
├── resume_docling.txt
└── resume_meta.json
```

PaddleOCR produces:

```text
output/
└── resume_paddle.txt
```

The Hybrid engine produces:

```text
output/
└── resume_hybrid.txt
```

### Docling metadata

The Docling engine additionally records metadata such as:

* Input file
* OCR confidence information
* Processing status
* Number of pages
* Processing device
* OCR engine

Example:

```json
{
  "input_file": "...",
  "confidence": {},
  "status": "...",
  "num_pages": 2,
  "device_used": "...",
  "engine": "Docling"
}
```

---

## Text Processing

OCR output can contain formatting artifacts, inconsistent spacing, or incorrectly positioned content.

The `utils/text_processing.py` module performs post-processing such as:

* Removing OCR artifacts
* Decoding common HTML entities
* Correcting selected OCR misreads
* Normalizing whitespace
* Reducing excessive line breaks
* Detecting contact information
* Repositioning contact information when appropriate

This is particularly useful for resume and structured-document extraction.

---

## Choosing an Engine

A practical starting point is:

| Document                                          | Recommended Engine |
| ------------------------------------------------- | ------------------ |
| Digital PDF                                       | Docling            |
| High-quality scanned PDF                          | Docling            |
| Complex image-based document                      | PaddleOCR          |
| Noisy or low-quality scan                         | Hybrid             |
| Document requiring table structure                | Docling            |
| Document requiring aggressive image preprocessing | Hybrid             |

Actual OCR quality depends on the source document, scan quality, language, layout, and installed OCR dependencies.

---

## GPU Support

The project includes GPU acceleration support where supported by the underlying OCR libraries and local environment.

For a CPU-only run:

```bash
python run.py document.pdf --no-gpu
```

For initial setup and troubleshooting, CPU execution is often the simplest way to verify that the pipeline is working before configuring GPU acceleration.

---

## Development

The project is intentionally organized around independent OCR engines.

This makes it possible to improve or replace one engine without changing the overall command-line interface.

The main execution flow is:

```text
run.py
  │
  ├── DoclingEngine
  ├── PaddleEngine
  └── HybridEngine
          │
          ▼
  Text processing utilities
          │
          ▼
       Output files
```

---

## Limitations

This repository currently provides a **command-line OCR pipeline** rather than a web-based application.

It does not currently include:

* Web UI
* REST API
* Database storage
* User authentication
* Resume scoring
* LLM-based resume analysis
* Automatic document classification

These can be added as separate layers without changing the fundamental OCR engine architecture.

---

## Roadmap

Potential future improvements include:

* [ ] Add automated tests for each OCR engine
* [ ] Improve cross-platform dependency handling
* [ ] Add configurable OCR languages
* [ ] Add more robust error handling
* [ ] Add structured JSON extraction
* [ ] Add OCR benchmarking between engines
* [ ] Add a web interface for document uploads
* [ ] Add side-by-side engine result comparison
* [ ] Add REST API support
* [ ] Add Docker support
* [ ] Add automated document processing workflows

---

## License

Add the repository's applicable license here.

If this repository is based on or incorporates code from other open-source projects, retain and comply with their respective licenses and attribution requirements.

## Acknowledgements

This project builds upon open-source OCR and document-processing technologies, including:

* [Docling](https://github.com/DS4SD/docling)
* [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
* [OpenCV](https://opencv.org/)
* [PyMuPDF](https://github.com/pymupdf/PyMuPDF)

Please refer to the respective projects for their documentation, licensing, and attribution requirements.
