import os
import re
import pandas as pd
from typing import Dict, Any, Optional
from loguru import logger
from PIL import Image

try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

def clean_extracted_amount(text: str) -> Optional[float]:
    """Helper to clean and convert extracted bill amount to float."""
    match = re.search(r'(?:£|\$|rs\.?|inr)?\s*(\d+(?:\.\d{2})?)', text, re.IGNORECASE)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            pass
    return None

def clean_extracted_units(text: str) -> Optional[float]:
    """Helper to clean and convert extracted units/kWh to float."""
    match = re.search(r'(\d+(?:\.\d+)?)', text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            pass
    return None

def extract_from_text(text: str) -> Dict[str, Any]:
    """Parses plain text using regex to find key electricity bill parameters."""
    result = {
        "billing_month": None,
        "bill_amount": None,
        "units_consumed": None,
        "billing_period": None,
        "consumer_number": None,
        "meter_reading": None
    }
    
    # 1. Billing Month
    months = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
              "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    for word in text.split():
        clean_word = re.sub(r'[^a-zA-Z]', '', word).lower()
        if clean_word in months:
            # Map shorthand to full name for display
            month_map = {
                "jan": "January", "feb": "February", "mar": "March", "apr": "April", "may": "May", "jun": "June",
                "jul": "July", "aug": "August", "sep": "September", "oct": "October", "nov": "November", "dec": "December"
            }
            result["billing_month"] = month_map.get(clean_word[:3], clean_word.capitalize())
            break
            
    # 2. Bill Amount
    # Searches patterns like: Bill Amount: 120.50, Total Due: £85.00, Rs. 1500, Amount: $99.99
    amount_patterns = [
        r'(?:total\s+due|bill\s+amount|amount\s+due|amount|charges|total)\s*(?::|=|-)?\s*(?:£|\$|rs\.?|inr)?\s*(\d+(?:\.\d{2})?)',
        r'(?:£|\$|rs\.?|inr)\s*(\d+(?:\.\d{2})?)'
    ]
    for pattern in amount_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            try:
                result["bill_amount"] = float(matches[0])
                break
            except ValueError:
                pass

    # 3. Units Consumed (kWh)
    units_patterns = [
        r'(?:units|units\s+consumed|energy\s+used|consumption|usage|kwh)\s*(?::|=|-)?\s*(\d+(?:\.\d+)?)',
        r'(\d+(?:\.\d+)?)\s*(?:units|kwh)'
    ]
    for pattern in units_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            try:
                result["units_consumed"] = float(matches[0])
                break
            except ValueError:
                pass

    # 4. Billing Period
    # Formats like: 01/01/2026 to 31/01/2026, 01-Jan-2026 - 31-Jan-2026
    period_match = re.search(r'(\d{2}[/\-\s](?:\d{2}|[a-zA-Z]{3})[/\-\s]\d{2,4}\s*(?:to|-)\s*\d{2}[/\-\s](?:\d{2}|[a-zA-Z]{3})[/\-\s]\d{2,4})', text, re.IGNORECASE)
    if period_match:
        result["billing_period"] = period_match.group(1)

    # 5. Consumer/Account Number
    consumer_patterns = [
        r'(?:consumer\s+(?:no|number)|account\s+(?:no|number)|meter\s+no|customer\s+id)\s*(?::|=|-)?\s*([a-z0-9\-]+)',
    ]
    for pattern in consumer_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            result["consumer_number"] = matches[0].strip()
            break

    # 6. Meter Reading
    meter_patterns = [
        r'(?:meter\s+reading|current\s+reading|reading)\s*(?::|=|-)?\s*(\d+(?:\.\d+)?)'
    ]
    for pattern in meter_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            try:
                result["meter_reading"] = float(matches[0])
                break
            except ValueError:
                pass

    return result

def extract_bill_details(file_path: str) -> Dict[str, Any]:
    """
    Main extraction service supporting PDF, CSV, Excel, PNG, JPG, JPEG.
    Extracts Billing Month, Bill Amount, Units Consumed, Billing Period, Consumer Number, Meter Reading.
    """
    logger.info(f"Triggering bill extraction service on: {file_path}")
    ext = os.path.splitext(file_path)[1].lower()
    
    extracted_text = ""
    ocr_attempted = False
    ocr_successful = False
    
    # 1. Extraction based on file formats
    if ext == ".csv":
        try:
            df = pd.read_csv(file_path)
            extracted_text = df.to_string()
            ocr_successful = True
        except Exception as e:
            logger.error(f"Failed to read CSV file: {str(e)}")
            
    elif ext in [".xls", ".xlsx"]:
        try:
            df = pd.read_excel(file_path)
            extracted_text = df.to_string()
            ocr_successful = True
        except Exception as e:
            logger.error(f"Failed to read Excel file: {str(e)}")
            
    elif ext == ".pdf":
        # Attempt text extraction using local pypdf/pdfplumber if available,
        # otherwise read pdf as text or fallback to OCR
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text_list = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text_list.append(t)
            extracted_text = "\n".join(text_list)
            if extracted_text.strip():
                ocr_successful = True
        except Exception as e:
            logger.warning(f"pypdf reader failed: {str(e)}. Attempting OCR/fallback parsing.")
            
        if not extracted_text.strip():
            # Try reading pdf as raw binary text for simple matches
            try:
                with open(file_path, "rb") as f:
                    content = f.read()
                    # extract ASCII strings
                    extracted_text = " ".join(re.findall(r'[a-zA-Z0-9\s\:\/\-\.\£\$\,]{4,}', content.decode('ascii', errors='ignore')))
            except Exception:
                pass

    elif ext in [".png", ".jpg", ".jpeg"]:
        ocr_attempted = True
        if HAS_TESSERACT:
            try:
                # Perform OCR using pytesseract
                img = Image.open(file_path)
                extracted_text = pytesseract.image_to_string(img)
                ocr_successful = True
                logger.info("Successfully ran Tesseract OCR on image.")
            except Exception as e:
                logger.warning(f"pytesseract image extraction failed: {str(e)}")
        else:
            logger.info("pytesseract is not installed. Falling back to manual verification prompt.")

    # 2. Parse text with heuristic regex rules
    parsed_data = extract_from_text(extracted_text)
    
    # 3. Compile final response
    parsed_data["ocr_available"] = HAS_TESSERACT
    parsed_data["ocr_attempted"] = ocr_attempted
    parsed_data["ocr_success"] = ocr_successful
    
    # Fallback default values if parsing yields empty results
    if parsed_data["bill_amount"] is None:
        parsed_data["bill_amount"] = 0.0
    if parsed_data["units_consumed"] is None:
        parsed_data["units_consumed"] = 0.0
    if parsed_data["meter_reading"] is None:
        parsed_data["meter_reading"] = 0.0
        
    return parsed_data
