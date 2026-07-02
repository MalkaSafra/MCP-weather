# 🇮🇱 Weather MCP - Israel Edition

פרויקט זה מממש שרת MCP (Model Context Protocol) מותאם אישית שמאפשר למודלי שפה (LLMs) לשלוף את תחזית מזג האוויר בישראל.
במקום להשתמש ב-API סטנדרטי, ה-MCP משתמש בספריית **Playwright** כדי לפתוח דפדפן, לנווט באתר מזג האוויר הישראלי, להקליד את שם העיר, לחלץ את התחזית (RAG) ולבסוף לסגור את הדפדפן.

## טכנולוגיות
* Python
* MCP SDK (FastMCP)
* Playwright (אוטומציית דפדפן)
* Cohere / LLM APIs

## איך להריץ את הפרויקט?
1. התקנת התלויות מהקובץ:
   `uv sync`
2. התקנת דפדפן כרום עבור אוטומציה:
   `uv run playwright install chromium`
3. הרצת הצ'אט בטרמינל:
   `uv run host.py`

## דוגמאות לשאלות שהסוכן יודע לענות עליהן:
* "מה מזג האוויר בחיפה היום?"
* "Will it be sunny on Shabbat in Jerusalem?"
* "האם צריך לקחת מטרייה לתל אביב מחר?"