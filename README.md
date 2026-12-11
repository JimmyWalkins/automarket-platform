# AutoMarket Platform

Fully automated marketing platform with:

- **Lead Generator**: Mock + manual lead capture with scoring
- **Auto Lead Responder**: Instant email responses on new leads
- **Sales Closer**: Pipeline stages, status updates, deal tracking
- **SEO Optimizer**: Keyword density analysis, meta suggestions
- **Website Builder**: Instant landing page generation
- **Google Ads Maker**: Headlines, descriptions, keywords generation
- **Dashboard**: Overview of leads and close rates

## Setup

```bash
pip install -r requirements.txt
python main.py
```

Open http://localhost:8000

## Features

### Lead Management
- POST /leads - Create lead (triggers auto-responder)
- GET /leads - List leads
- PATCH /leads/{id} - Update status/notes/score
- GET /pipeline - Sales pipeline summary

### Tools
- POST /leads/generate - Generate mock leads by keyword
- POST /seo/optimize - Analyze and optimize content
- POST /website/generate - Build landing page HTML
- POST /ads/generate - Create Google Ads copy

## Production Notes

For full automation:
1. Configure SMTP for real emails
2. Integrate Google Ads API (google-ads library) for live campaigns
3. Add web scraping (Scrapy, Playwright) or APIs (Apollo, Hunter) for real lead gen
4. Deploy with Docker or on Vercel/Railway
5. Add authentication
6. Integrate n8n or Mautic for advanced workflows

This is a functional prototype ready to extend.
