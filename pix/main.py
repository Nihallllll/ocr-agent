from pix2text import Pix2Text

img_fp = 'D:\AI-Agents\OCR-agent\pix\Class-10-Maths-Chapter-4-Quadratic-Equations-MCQs-For-Practice.pdf'
p2t = Pix2Text.from_config()
doc = p2t.recognize_pdf(img_fp, page_numbers=[0, 1])
print(doc.to_markdown('output-md'))