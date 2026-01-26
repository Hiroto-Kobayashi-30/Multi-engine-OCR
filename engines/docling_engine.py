import logging
import json
from pathlib import Path
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from utils.text_processing import clean_text_artifacts, reposition_contact_block, clean_nans

log = logging.getLogger("DoclingEngine")

class DoclingEngine:
    def __init__(self, use_gpu=True):
        self.pipeline_options = PdfPipelineOptions()
        self.pipeline_options.do_ocr = True
        self.pipeline_options.do_table_structure = True
        self.pipeline_options.table_structure_options.do_cell_matching = True
        self.pipeline_options.ocr_options.lang = ["en"]

        if use_gpu:
            try:
                self.pipeline_options.accelerator_options = AcceleratorOptions(
                    num_threads=4, device=AcceleratorDevice.GPU
                )
                log.info("🚀 Using GPU for Docling OCR.")
            except Exception as e:
                log.warning(f"⚠️ GPU not available, falling back to CPU: {e}")
                self.pipeline_options.accelerator_options = AcceleratorOptions(
                    num_threads=4, device=AcceleratorDevice.CPU
                )
        else:
            self.pipeline_options.accelerator_options = AcceleratorOptions(
                num_threads=4, device=AcceleratorDevice.CPU
            )

        self.converter = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=self.pipeline_options)}
        )

    def run(self, pdf_path: str, output_dir: str = "output"):
        pdf_file = Path(pdf_path)
        if not pdf_file.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        log.info(f"🔍 Converting PDF → Text (Docling): {pdf_file.name}")
        result = self.converter.convert(pdf_file)

        # Extract text and clean
        text_content = result.document.export_to_markdown(strict_text=True)
        text_content = clean_text_artifacts(text_content)
        text_content = reposition_contact_block(text_content)

        # Prepare output
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        text_path = out_dir / f"{pdf_file.stem}_docling.txt"
        with text_path.open("w", encoding="utf-8") as fp:
            fp.write(text_content)

        # Save metadata
        confidence_info = result.confidence.model_dump() if result.confidence else {}
        meta = {
            "input_file": str(pdf_file.resolve()),
            "confidence": confidence_info,
            "status": getattr(result.status, "name", str(result.status)),
            "num_pages": result.document.num_pages() if hasattr(result.document, "num_pages") else None,
            "device_used": str(self.pipeline_options.accelerator_options.device.name),
            "engine": "Docling"
        }
        meta = clean_nans(meta)
        meta_path = out_dir / f"{pdf_file.stem}_meta.json"
        with meta_path.open("w", encoding="utf-8") as fp:
            json.dump(meta, fp, indent=2)

        return text_path, meta_path
