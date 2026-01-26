import logging
import json
import cv2
import numpy as np
import fitz # PyMuPDF
from pathlib import Path
from PIL import Image
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.document_converter import DocumentConverter, ImageFormatOption
from utils.text_processing import clean_text_artifacts, reposition_contact_block, clean_nans

log = logging.getLogger("HybridEngine")

class HybridEngine:
    def __init__(self, use_gpu=True):
        self.pipeline_options = PdfPipelineOptions()
        self.pipeline_options.do_ocr = True
        self.pipeline_options.do_table_structure = False # Better for images
        self.pipeline_options.ocr_options.lang = ["en"]

        if use_gpu:
            try:
                self.pipeline_options.accelerator_options = AcceleratorOptions(
                    num_threads=4, device=AcceleratorDevice.GPU
                )
            except:
                self.pipeline_options.accelerator_options = AcceleratorOptions(
                    num_threads=4, device=AcceleratorDevice.CPU
                )
        else:
            self.pipeline_options.accelerator_options = AcceleratorOptions(
                num_threads=4, device=AcceleratorDevice.CPU
            )

        self.converter = DocumentConverter(
            format_options={InputFormat.IMAGE: ImageFormatOption(pipeline_options=self.pipeline_options)}
        )

    def pdf_to_enhanced_images(self, pdf_path, output_dir, dpi=200):
        pdf = fitz.open(pdf_path)
        img_paths = []
        out_dir = Path(output_dir) / "temp_images"
        out_dir.mkdir(parents=True, exist_ok=True)

        for i, page in enumerate(pdf):
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            img_np = np.array(img)
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            gray = clahe.apply(gray)
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 15)
            denoised = cv2.fastNlMeansDenoising(thresh, h=10)
            
            kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
            sharpened = cv2.filter2D(denoised, -1, kernel)
            final_img = cv2.cvtColor(sharpened, cv2.COLOR_GRAY2RGB)
            
            img_path = out_dir / f"page_{i+1}.png"
            Image.fromarray(final_img).save(img_path)
            img_paths.append(str(img_path))
        
        pdf.close()
        return img_paths

    def run(self, pdf_path: str, output_dir: str = "output"):
        pdf_file = Path(pdf_path)
        log.info(f"🔍 Converting PDF → Text (Hybrid): {pdf_file.name}")
        
        image_paths = self.pdf_to_enhanced_images(pdf_path, output_dir)
        full_text = ""
        
        for img_path in image_paths:
            try:
                result = self.converter.convert(img_path)
                text = result.document.export_to_markdown(strict_text=True)
                full_text += text + "\n"
            except Exception as e:
                log.warning(f"⚠️ OCR error on {img_path}: {e}")

        text_content = clean_text_artifacts(full_text)
        text_content = reposition_contact_block(text_content)

        out_dir = Path(output_dir)
        text_path = out_dir / f"{pdf_file.stem}_hybrid.txt"
        with text_path.open("w", encoding="utf-8") as f:
            f.write(text_content)
        
        # Cleanup temp images
        for p in image_paths:
            try: Path(p).unlink()
            except: pass
        try: (out_dir / "temp_images").rmdir()
        except: pass

        return text_path, None
