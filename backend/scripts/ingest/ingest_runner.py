# backend/scripts/ingest/ingest_runner.py
"""
Run this as a background worker or cron job.
It ingests: ICAR PDFs, CommodityOnline Mandi prices, IMD or fallback weather.
"""

import asyncio
import logging
import aiohttp
import datetime
import uuid
from pathlib import Path
import json
from ..app.services.embeddings_service import embeddings_svc
from ..app.services.qdrant_service import qdrant
from ..app.db import db
from ..app.utils.chunking import chunk_text  # next file
from ..config import settings
from ..utils.retries import retry_async

logger = logging.getLogger("kisansahayak.ingest_runner")

HEADERS = {"User-Agent":"KisanSahayak/1.0 (+https://example.org)"}

async def fetch_url(session: aiohttp.ClientSession, url: str):
    async with session.get(url, timeout=30, headers=HEADERS) as resp:
        resp.raise_for_status()
        return await resp.read()

async def ingest_pdf(session, pdf_url: str, source_name: str = "ICAR"):
    """
    Download PDF, extract text, chunk, embed, upsert to Qdrant, store metadata in Postgres
    """
    logger.info("Ingesting PDF: %s", pdf_url)
    bin_data = await retry_async(fetch_url, session, pdf_url, retries=4, initial_delay=1)
    # Save temporarily
    tmp_path = Path("/tmp") / f"{uuid.uuid4()}.pdf"
    tmp_path.write_bytes(bin_data)
    # Extract text using PyPDF2 (simple approach)
    import PyPDF2
    reader = PyPDF2.PdfReader(str(tmp_path))
    full_text = []
    for p in reader.pages:
        try:
            full_text.append(p.extract_text() or "")
        except Exception:
            continue
    text = "\n".join(full_text)
    if not text.strip():
        logger.warning("Empty text extracted from PDF %s", pdf_url)
        return

    # Save document metadata in Postgres
    document_id = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO documents (id, title, source, source_url, retrieved_at, metadata) VALUES ($1,$2,$3,$4,$5,$6)",
        document_id, Path(pdf_url).name, source_name, pdf_url, datetime.datetime.utcnow(), json.dumps({"orig_file": str(tmp_path)})
    )

    # Chunk text
    chunks = chunk_text(text, max_tokens=settings.MAX_CHUNK_TOKENS)
    vectors = embeddings_svc.embed_texts(chunks)
    # Ensure qdrant collection VECTORSIZE
    qdrant.ensure_collection(vector_size=len(vectors[0]))

    points = []
    for i, (chunk, vec) in enumerate(zip(chunks, vectors)):
        point_id = f"{document_id}--{i}"
        payload = {
            "source_url": pdf_url,
            "retrieved_at": datetime.datetime.utcnow().isoformat() + "Z",
            "doc_id": document_id,
            "chunk_order": i,
            "excerpt": chunk[:500],
            "text": chunk,
            "source": source_name
        }
        from qdrant_client.models import PointStruct
        points.append(PointStruct(id=point_id, vector=vec.tolist(), payload=payload))
        # insert mapping in Postgres to keep link
        await db.execute(
            "INSERT INTO qdrant_chunks (qdrant_id, document_id, chunk_order, text_excerpt) VALUES ($1,$2,$3,$4)",
            point_id, document_id, i, payload["excerpt"]
        )

    # Upsert to Qdrant
    qdrant.upsert_points(points)
    logger.info("PDF ingestion complete: %s -> %d chunks", pdf_url, len(points))

async def ingest_commodityonline_prices(session, list_url:str):
    """
    Scrape commodityonline or other market price pages and insert into mandi_prices.
    Must implement polite scraping, retry, and fallback.
    """
    logger.info("Ingesting prices from %s", list_url)
    text = await retry_async(fetch_url, session, list_url)
    # Basic parsing with BeautifulSoup
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(text, "lxml")
    # This is example — real selectors must be adapted per site
    rows = soup.select("table.market-table tr")
    for r in rows:
        try:
            cols = [c.get_text(strip=True) for c in r.select("td")]
            if len(cols) < 4:
                continue
            crop_name = cols[0]
            mandi = cols[1]
            price = float(cols[2].replace(",", ""))
            unit = cols[3]
            # Find crop id or create
            crop_row = await db.fetchrow("SELECT id FROM crops WHERE lower(name)=lower($1) LIMIT 1", crop_name)
            crop_id = crop_row["id"] if crop_row else None
            await db.execute(
                "INSERT INTO mandi_prices (crop_id, mandi_name, state, district, price, unit, source_url, source_retrieved_at, raw_payload) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                crop_id, mandi, None, None, price, unit, list_url, datetime.datetime.utcnow(), json.dumps({"raw_text": cols})
            )
        except Exception as e:
            logger.debug("Row parse error: %s", e)
    logger.info("Price ingestion complete for %s", list_url)

async def ingest_weather_snapshot(session, lat: float, lon: float, source_name="Open-Meteo"):
    """
    Fetch weather snapshot from Open-Meteo as fallback to IMD.
    """
    logger.info("Ingesting weather for %s,%s", lat, lon)
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,precipitation,relativehumidity_2m&current_weather=true"
    data = await retry_async(fetch_url, session, url, retries=3)
    payload = json.loads(data)
    # Insert into documents table or a specialized weather table (we'll store as document for traceability)
    doc_id = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO documents (id, title, source, source_url, retrieved_at, metadata) VALUES ($1,$2,$3,$4,$5,$6)",
        doc_id, f"Weather snapshot {lat},{lon}", source_name, url, datetime.datetime.utcnow(), json.dumps(payload)
    )
    # Optionally index key facts into qdrant as tiny docs so RAG can cite weather facts
    text = json.dumps(payload)
    chunks = [text]
    vectors = embeddings_svc.embed_texts(chunks)
    from qdrant_client.models import PointStruct
    p = PointStruct(id=f"{doc_id}-0", vector=vectors[0].tolist(), payload={"source_url":url, "retrieved_at": datetime.datetime.utcnow().isoformat()+"Z", "text":text, "excerpt":text[:400], "source": source_name})
    qdrant.ensure_collection(vector_size=len(vectors[0]))
    qdrant.upsert_points([p])
    await db.execute(
        "INSERT INTO qdrant_chunks (qdrant_id, document_id, chunk_order, text_excerpt) VALUES ($1,$2,$3,$4)",
        f"{doc_id}-0", doc_id, 0, text[:400]
    )
    logger.info("Weather ingestion stored: %s", url)


async def run_full_cycle():
    # Example URLs - replace with live lists that you maintain
    pdfs = [
        # example ICAR PDF urls (replace)
        "https://example.org/icar_advisory_sample.pdf"
    ]
    price_urls = [
        "https://www.commodityonline.com/marketquote/mandi-prices.php"
    ]
    async with aiohttp.ClientSession() as session:
        for p in pdfs:
            try:
                await ingest_pdf(session, p, source_name="ICAR")
            except Exception as e:
                logger.exception("PDF ingestion failed: %s", e)
        for pu in price_urls:
            try:
                await ingest_commodityonline_prices(session, pu)
            except Exception as e:
                logger.exception("Price ingestion failed: %s", e)
        # Example weather snapshot for a default location (should be replaced by many)
        try:
            await ingest_weather_snapshot(session, lat=26.8467, lon=80.9462, source_name="Open-Meteo")
        except Exception as e:
            logger.exception("Weather ingestion failed: %s", e)

# Entry point
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_full_cycle())
