import csv
import io
from typing import Any

from app.services.analytics import report_dict


def csv_bytes(report: Any) -> bytes:
    data = report_dict(report)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["metric", "value", "category"])
    for metric in data["metrics"]: writer.writerow([metric["name"], metric["value"], metric["category"]])
    writer.writerow([]); writer.writerow(["recommendation", "priority", "category"])
    for item in data["recommendations"]: writer.writerow([item["text"], item["priority"], item["category"]])
    return output.getvalue().encode("utf-8")


def pdf_bytes(report: Any) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        from reportlab.lib import colors
    except Exception as exc:
        raise RuntimeError("PDF export requires ReportLab. Install the backend dependencies and try again.") from exc
    data = report_dict(report); output = io.BytesIO(); doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=.65*inch, leftMargin=.65*inch, topMargin=.6*inch, bottomMargin=.6*inch); styles=getSampleStyleSheet(); story=[Paragraph("AI Interview Assistant", styles["Title"]), Paragraph("Performance Report", styles["Heading2"]), Spacer(1, .2*inch)]
    score_rows=[["Overall", "Technical", "Communication", "Confidence", "Body Language", "Resume"],[data["scores"]["overall"],data["scores"]["technical"],data["scores"]["communication"],data["scores"]["confidence"],data["scores"]["body_language"],data["scores"]["resume"]]]
    table=Table(score_rows, repeatRows=1); table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#635bff")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.25,colors.lightgrey),("ALIGN",(0,0),(-1,-1),"CENTER"),("PADDING",(0,0),(-1,-1),8)])); story += [table, Spacer(1,.25*inch), Paragraph("Performance metrics", styles["Heading2"])]
    for metric in data["metrics"]: story.append(Paragraph(f"{metric['name']}: {metric['value']} ({metric['category']})", styles["BodyText"]))
    story += [Spacer(1,.2*inch), Paragraph("Recommendations", styles["Heading2"])]
    for item in data["recommendations"]: story.append(Paragraph(f"[{item['priority'].upper()}] {item['text']}", styles["BodyText"]))
    story += [Spacer(1,.2*inch), Paragraph("Learning plan", styles["Heading2"])]
    for item in data["learning_plan"]: story.append(Paragraph(f"{item['title']} — {item['estimated_hours']} hours", styles["BodyText"])); story.append(Paragraph(item["description"], styles["BodyText"]))
    doc.build(story); return output.getvalue()
