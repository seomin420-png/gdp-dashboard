import easyocr
import re
import datetime

reader = easyocr.Reader(['ko', 'en'])

def extract_info_from_image(image_bytes):
    results = reader.readtext(image_bytes, detail=0) 
    
    extracted_ticker = ""
    extracted_date = datetime.date.today()
    
    for text in results:
        if "KODEX" in text.upper() or "레버리지" in text:
            extracted_ticker = text
        elif not extracted_ticker and len(text) > 2 and not re.search(r'\d', text):
            extracted_ticker = text
            
        date_match = re.search(r'(\d{1,2})[/-](\d{1,2})', text)
        if date_match:
            month = int(date_match.group(1))
            day = int(date_match.group(2))
            current_year = datetime.date.today().year
            try:
                extracted_date = datetime.date(current_year, month, day)
            except ValueError:
                pass
                
    if not extracted_ticker:
        extracted_ticker = "추출 실패 (직접 입력)"
        
    return extracted_ticker, extracted_date