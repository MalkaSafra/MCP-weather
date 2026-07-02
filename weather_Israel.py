import asyncio
from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright, Page, Browser, Playwright

mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"

# משתנים גלובליים לשמירת מצב הדפדפן בין קריאות שונות של ה-LLM
_playwright: Playwright | None = None
_browser: Browser | None = None
_page: Page | None = None

async def get_page() -> Page:
    """
    פונקציית עזר שמוודאת שהדפדפן פתוח. 
    אם הוא סגור - היא פותחת אותו ומחזירה את הדף הנוכחי.
    """
    global _playwright, _browser, _page
    if _page is None:
        _playwright = await async_playwright().start()
        # headless=False כדי שנראה את הדפדפן נפתח על המסך כפי שנדרש במטלה
        _browser = await _playwright.chromium.launch(headless=False)
        _page = await _browser.new_page()
    return _page


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Opens the browser and navigates to the Israel weather forecast page."""
    page = await get_page()
    try:
        await page.goto(FORECAST_URL, timeout=30000)
        # ממתינים שהדף יטען במלואו
        await page.wait_for_load_state("networkidle")
        return f"Successfully opened weather forecast page at {FORECAST_URL}"
    except PlaywrightTimeout:
        return "Timeout error: The weather page took too long to load."


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Enters the specified city name into the search field on the weather page.
    
    Args:
        city: The name of the city in Israel (in Hebrew, e.g., 'ירושלים').
    """
    page = await get_page()
    
    try:
        # חיפוש שורת הטקסט באתר
        search_input = page.locator("input[type='text'], input[placeholder*='חיפוש'], input[placeholder*='עיר']").first
        await search_input.fill(city)
        
        # המתנה קצרה כדי לאפשר לרשימה הנפתחת (Dropdown) להופיע
        await asyncio.sleep(1.5)
        return f"Successfully entered the city '{city}' into the search field."
    except Exception as e:
        return f"Failed to enter city name. Error: {str(e)}"


@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Selects the first city from the dropdown list by pressing Enter."""
    page = await get_page()
    
    try:
        # לחיצה על אנטר לרוב בוחרת את התוצאה הראשונה בהשלמה האוטומטית
        await page.keyboard.press("Enter")
        
        # המתנה כדי לתת לדף התחזית של העיר להיטען
        await asyncio.sleep(3.0)
        return "Successfully selected the city from the dropdown and loaded the forecast."
    except Exception as e:
         return f"Failed to select city. Error: {str(e)}"


@mcp.tool()
async def extract_weather_info_israel() -> str:
    """Extracts the weather forecast information from the current loaded page and cleans it up (RAG)."""
    page = await get_page()
    
    try:
        # חילוץ כל הטקסט החשוף מתוך גוף הדף
        text_content = await page.evaluate("document.body.innerText")
        
        # ניקוי הטקסט: הסרת שורות ריקות ורווחים מיותרים כדי לחסוך בטוקנים
        lines = [line.strip() for line in text_content.splitlines() if line.strip()]
        cleaned_text = "\n".join(lines)
        
        return f"Extracted Weather Data from page:\n{cleaned_text}"
    except Exception as e:
         return f"Failed to extract weather data. Error: {str(e)}"


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()