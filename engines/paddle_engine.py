import os
import json
import logging
import numpy as np
import cv2
from pathlib import Path
from PIL import Image
from pdf2image import convert_from_path
from paddleocr import PaddleOCR
from utils.text_processing import clean_text_artifacts

log = logging.getLogger("PaddleEngine")

class PaddleEngine:
    def __init__(self, lang="en", use_gpu=True):
        self.ocr = PaddleOCR(lang=lang, use_gpu=use_gpu)

    def pdf_to_images(self, pdf_path, dpi=240, max_side=2200):
        pages = convert_from_path(pdf_path, dpi=dpi)
        images = []
        for i, p in enumerate(pages, 1):
            img = np.array(p.convert("RGB"))
            h, w = img.shape[:2]
            scale = min(1.0, max_side / max(h, w))
            if scale < 0.999:
                img = cv2.resize(img, (int(w*scale), int(h*scale)), interpolation=cv2.INTER_AREA)
            images.append(img)
        return images

    def preprocess(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        # De-skew
        edges = cv2.Canny(gray, 50, 150)
        coords = np.column_stack(np.where(edges > 0))
        angle = 0.0
        if coords.size > 0:
            rect = cv2.minAreaRect(coords)
            angle = rect[-1]
            if angle < -45: angle = -(90 + angle)
            else: angle = -angle
        (h, w) = gray.shape[:2]
        M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        rotated = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        
        den = cv2.fastNlMeansDenoising(rotated, h=7)
        th = cv2.adaptiveThreshold(den, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2,1))
        closed = cv2.morphologyEx(th, cv2.MORPH_CLOSE, kernel, iterations=1)
        return closed

    def merge_boxes_into_lines(self, items):
        enriched = []
        heights = []
        for poly, (txt, sc) in items:
            xs = [pt[0] for pt in poly]; ys = [pt[1] for pt in poly]
            x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
            cx = 0.5 * (x0 + x1); cy = 0.5 * (y0 + y1)
            h = max(1.0, y1 - y0)
            heights.append(h)
            enriched.append({"text": txt, "score": sc, "x0": x0, "x1": x1, "cy": cy})
        
        if not enriched: return ""
        
        y_tol = np.median(heights) * 0.6
        lines = []
        for token in sorted(enriched, key=lambda t: t["cy"]):
            placed = False
            for line in lines:
                line_cy = np.mean([t["cy"] for t in line])
                if abs(token["cy"] - line_cy) <= y_tol:
                    line.append(token); placed = True; break
            if not placed: lines.append([token])
        
        merged_lines = []
        for line in lines:
            line = sorted(line, key=lambda t: t["x0"])
            merged_lines.append(" ".join([t["text"] for t in line]))
        
        return "\n".join(merged_lines)

    def run(self, pdf_path: str, output_dir: str = "output"):
        pdf_file = Path(pdf_path)
        log.info(f"🔍 Converting PDF → Text (PaddleOCR): {pdf_file.name}")
        
        images = self.pdf_to_images(pdf_path)
        full_text = ""
        
        for i, img in enumerate(images):
            prepped = self.preprocess(img)
            res = self.ocr.ocr(prepped, cls=False)[0]
            if res:
                page_text = self.merge_boxes_into_lines(res)
                full_text += page_text + "\n\n"
        
        full_text = clean_text_artifacts(full_text)
        
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        text_path = out_dir / f"{pdf_file.stem}_paddle.txt"
        with text_path.open("w", encoding="utf-8") as f:
            f.write(full_text)
            
        return text_path, None
