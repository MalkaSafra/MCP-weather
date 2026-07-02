import asyncio
from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright, Page, Browser, Playwright

mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"

_playwright: Playwright | None = None
_browser: Browser | None = None
_page: Page | None = None

async def get_page() -> Page:
    global _playwright, _browser, _page
    if _page is None:
        _playwright = await async_playwright().start()
        _browser = await _playwright.chromium.launch(headless=False)
        _page = await _browser.new_page()
    return _page


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Opens the browser and navigates to the Israel weather forecast page."""
    page = await get_page()
    try:
        await page.goto(FORECAST_URL, wait_until="domcontentloaded", timeout=60000)
        return f"Successfully opened weather forecast page at {FORECAST_URL}"
    except PlaywrightTimeout:
        return "Timeout error: The weather page took too long to load."


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Enters the specified city name into the search field.
    IMPORTANT: You must pass the city name in HEBREW (e.g., 'תל אביב').
    """
    page = await get_page()
    try:
        search_input = page.locator("input[type='text']:visible, input[type='search']:visible, input[placeholder*='חיפוש']:visible").first
        await search_input.wait_for(state="visible", timeout=15000)
        await search_input.click()
        await search_input.fill(city)
        await asyncio.sleep(2.0) # המתנה לפתיחת החלונית
        return f"Successfully entered the city '{city}' into the search field."
    except Exception as e:
        return f"Failed to enter city name. Error: {str(e)}"


@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Selects the specific city from the search results to load its detailed forecast."""
    page = await get_page()
    try:
        # חזרה לפוקוס על שורת החיפוש, ירידה למטה עם החץ ובחירה עם אנטר
        search_input = page.locator("input[type='text']:visible, input[type='search']:visible, input[placeholder*='חיפוש']:visible").first
        await search_input.focus()
        await search_input.press("ArrowDown")
        await asyncio.sleep(0.5)
        await search_input.press("Enter")
        
        # ממתינים שהעמוד החדש של העיר יטען
        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(3.0)
        return "Successfully navigated to the specific city's forecast page."
    except Exception as e:
         return f"Failed to select city. Error: {str(e)}"


@mcp.tool()
async def extract_weather_info_israel() -> str:
    """Extracts the specific weather forecast information from the loaded city page."""
    page = await get_page()
    try:
        # מיקוד החילוץ באזור התוכן המרכזי כדי למנוע "רעש" (Noisy RAG) משאר האתר
        content = await page.evaluate('''() => {
            const mainNode = document.querySelector('main, #main, .content, .forecast-container, article') || document.body;
            return mainNode.innerText;
        }''')
        
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        cleaned_text = "\n".join(lines)
        return f"Extracted Weather Data:\n{cleaned_text}"
    except Exception as e:
         return f"Failed to extract weather data. Error: {str(e)}"


@mcp.tool()
async def close_weather_browser_israel() -> str:
    """Closes the browser. Call this tool ONLY when you have fully finished answering the user's query."""
    global _playwright, _browser, _page
    try:
        if _browser:
            await _browser.close()
        if _playwright:
            await _playwright.stop()
        
        _page = None
        _browser = None
        _playwright = None
        return "Successfully closed the browser."
    except Exception as e:
        return f"Failed to close browser. Error: {str(e)}"


def main():
    mcp.run(transport="stdio")

if __name__ == "__main__":
    main()