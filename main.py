from fastapi import FastAPI, HTTPException, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import json
import os
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
import random

app = FastAPI(title="AutoMarket Platform", description="Fully Automated Marketing Platform")

# Database setup
DB_PATH = "marketing.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS leads
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT, email TEXT, phone TEXT, company TEXT,
                  source TEXT, status TEXT DEFAULT 'new',
                  score INTEGER DEFAULT 0, notes TEXT,
                  created_at TEXT, updated_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS campaigns
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT, type TEXT, content TEXT,
                  status TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS websites
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  business_name TEXT, description TEXT, html TEXT,
                  created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS ads
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  product TEXT, headlines TEXT, descriptions TEXT,
                  keywords TEXT, created_at TEXT)''')
    conn.commit()
    conn.close()

init_db()

templates = Jinja2Templates(directory="templates")

# Models
class LeadCreate(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    company: Optional[str] = None
    source: str = "manual"

class LeadUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    score: Optional[int] = None

# Auto responder templates
RESPONDER_TEMPLATES = {
    "new": "Hi {name}, thanks for your interest! We'll be in touch soon.",
    "qualified": "Hi {name}, great to connect. Here's more info on how we can help {company}.",
    "closed": "Congratulations {name}! Welcome aboard."
}

def send_auto_email(to_email: str, subject: str, body: str):
    # Mock send - in production configure SMTP
    print(f"AUTO EMAIL to {to_email}: {subject}\n{body}")
    # Uncomment for real SMTP:
    # msg = MIMEText(body)
    # msg['Subject'] = subject
    # msg['From'] = 'noreply@automarket.com'
    # msg['To'] = to_email
    # with smtplib.SMTP('smtp.example.com') as server:
    #     server.send_message(msg)
    return True

def score_lead(lead: dict) -> int:
    score = 50
    if lead.get('company'): score += 20
    if lead.get('phone'): score += 10
    if 'demo' in (lead.get('notes') or '').lower(): score += 20
    return min(score, 100)

# Routes
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM leads ORDER BY created_at DESC LIMIT 20")
    leads = c.fetchall()
    c.execute("SELECT COUNT(*) FROM leads")
    total_leads = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE status='closed_won'")
    closed = c.fetchone()[0]
    conn.close()
    return templates.TemplateResponse("dashboard.html", {
        "request": request, "leads": leads, "total_leads": total_leads, "closed": closed
    })

@app.post("/leads")
async def create_lead(lead: LeadCreate):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.now().isoformat()
    score = score_lead(lead.dict())
    c.execute('''INSERT INTO leads (name, email, phone, company, source, status, score, created_at, updated_at)
                 VALUES (?, ?, ?, ?, ?, 'new', ?, ?, ?)''',
              (lead.name, lead.email, lead.phone, lead.company, lead.source, score, now, now))
    lead_id = c.lastrowid
    conn.commit()
    conn.close()
    
    # Auto responder
    template = RESPONDER_TEMPLATES["new"]
    body = template.format(name=lead.name, company=lead.company or "your company")
    send_auto_email(lead.email, "Thanks for reaching out!", body)
    
    return {"id": lead_id, "score": score, "message": "Lead created and auto-responded"}

@app.get("/leads")
async def list_leads(status: Optional[str] = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if status:
        c.execute("SELECT * FROM leads WHERE status=? ORDER BY created_at DESC", (status,))
    else:
        c.execute("SELECT * FROM leads ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "email": r[2], "status": r[6], "score": r[7]} for r in rows]

@app.patch("/leads/{lead_id}")
async def update_lead(lead_id: int, update: LeadUpdate):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    updates = []
    params = []
    if update.status:
        updates.append("status=?")
        params.append(update.status)
    if update.notes:
        updates.append("notes=?")
        params.append(update.notes)
    if update.score is not None:
        updates.append("score=?")
        params.append(update.score)
    if not updates:
        raise HTTPException(400, "No updates")
    updates.append("updated_at=?")
    params.append(datetime.now().isoformat())
    params.append(lead_id)
    c.execute(f"UPDATE leads SET {', '.join(updates)} WHERE id=?", params)
    conn.commit()
    conn.close()
    return {"message": "Lead updated"}

@app.post("/seo/optimize")
async def seo_optimize(content: str = Form(...), keyword: str = Form(...)):
    # Basic SEO analysis
    words = content.lower().split()
    keyword_count = words.count(keyword.lower())
    density = (keyword_count / len(words) * 100) if words else 0
    suggestions = []
    if density < 1:
        suggestions.append("Increase keyword density (aim for 1-2%)")
    if density > 3:
        suggestions.append("Reduce keyword density to avoid stuffing")
    if len(content) < 300:
        suggestions.append("Add more content (aim for 300+ words)")
    meta_title = f"{keyword.title()} - Optimized Landing Page"
    meta_desc = content[:150] + "..." if len(content) > 150 else content
    return {
        "keyword_density": round(density, 2),
        "suggestions": suggestions,
        "meta_title": meta_title,
        "meta_description": meta_desc,
        "score": max(0, 100 - abs(density - 1.5) * 20)
    }

@app.post("/website/generate")
async def generate_website(business_name: str = Form(...), description: str = Form(...), cta: str = Form("Get Started")):
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{business_name} - {description[:50]}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; }}
        .hero {{ background: #007bff; color: white; padding: 100px 20px; text-align: center; }}
        .cta {{ background: #28a745; color: white; padding: 15px 30px; text-decoration: none; border-radius: 5px; }}
        .content {{ padding: 40px; max-width: 800px; margin: auto; }}
    </style>
</head>
<body>
    <div class="hero">
        <h1>{business_name}</h1>
        <p>{description}</p>
        <a href="#contact" class="cta">{cta}</a>
    </div>
    <div class="content">
        <h2>About Us</h2>
        <p>{description}</p>
        <form id="contact">
            <input type="text" placeholder="Name" required><br><br>
            <input type="email" placeholder="Email" required><br><br>
            <button type="submit">Submit</button>
        </form>
    </div>
</body>
</html>'''
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO websites (business_name, description, html, created_at) VALUES (?, ?, ?, ?)",
              (business_name, description, html, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {"html": html, "message": "Website generated"}

@app.post("/ads/generate")
async def generate_ads(product: str = Form(...), benefits: str = Form(...)):
    headlines = [
        f"Best {product} - Limited Time",
        f"Get {product} Today - Free Trial",
        f"{product} That Actually Works",
        f"Premium {product} for Less"
    ]
    descriptions = [
        f"Discover why thousands choose our {product}. {benefits}. Start free today!",
        f"Transform your results with {product}. {benefits}. No risk.",
        f"Join the leaders using {product}. {benefits}."
    ]
    keywords = [product.lower(), f"best {product}", f"{product} service", f"buy {product}", f"{product} near me"]
    ads_data = {
        "headlines": headlines,
        "descriptions": descriptions,
        "keywords": keywords
    }
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO ads (product, headlines, descriptions, keywords, created_at) VALUES (?, ?, ?, ?, ?)",
              (product, json.dumps(headlines), json.dumps(descriptions), json.dumps(keywords), datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return ads_data

@app.post("/leads/generate")
async def generate_leads(keyword: str = Form(...), location: str = Form("US"), count: int = Form(10)):
    # Mock lead generation - in production use scraping APIs or databases
    mock_leads = []
    for i in range(min(count, 20)):
        name = f"Lead {random.randint(1000,9999)}"
        email = f"contact{i}@example{random.randint(1,100)}.com"
        company = f"{keyword.title()} Corp {i}"
        mock_leads.append({
            "name": name, "email": email, "company": company, "source": f"search:{keyword}"
        })
    return {"leads": mock_leads, "note": "Mock data - integrate real scrapers/APIs for production"}

@app.get("/pipeline")
async def sales_pipeline():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    stages = ['new', 'contacted', 'qualified', 'proposal', 'closed_won', 'closed_lost']
    pipeline = {}
    for stage in stages:
        c.execute("SELECT COUNT(*), AVG(score) FROM leads WHERE status=?", (stage,))
        count, avg_score = c.fetchone()
        pipeline[stage] = {"count": count or 0, "avg_score": round(avg_score or 0, 1)}
    conn.close()
    return pipeline

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
