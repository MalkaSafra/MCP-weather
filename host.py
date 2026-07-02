import asyncio
import os
import json
import httpx
from contextlib import AsyncExitStack
from typing import Any
from client import MCPClient
from dotenv import load_dotenv

load_dotenv()

class ChatHost:
    def __init__(self):
        # חיבור לשרת ה-MCP הישראלי שבנית
        self.mcp_clients: list[MCPClient] = [MCPClient("./weather_Israel.py")]
        self.tool_clients: dict[str, tuple[MCPClient, str]] = {}
        self.clients_connected = False
        self.exit_stack = AsyncExitStack()
        
        # שליפת המפתח של Cohere מקובץ ה-.env
        self.api_key = os.getenv("COHERE_API_KEY")
        if not self.api_key:
            print("⚠️ שגיאה: לא נמצא מפתח COHERE_API_KEY בקובץ ה-.env")
            exit(1)
            
        # יצירת לקוח אסינכרוני של httpx עם עקיפת אימות נטפרי
        transport = httpx.AsyncHTTPTransport(verify=False)
        self.client = httpx.AsyncClient(transport=transport, timeout=120.0)

    async def connect_mcp_clients(self):
        if self.clients_connected:
            return

        for client in self.mcp_clients:
            if client.session is None:
                await client.connect_to_server()

        if not self.mcp_clients:
            raise RuntimeError("No MCP clients are connected")

        self.clients_connected = True

    async def get_available_tools(self) -> list[dict[str, Any]]:
        await self.connect_mcp_clients()
        self.tool_clients = {}
        available_tools = []

        for client in self.mcp_clients:
            if client.session is None:
                continue

            try:
                response = await client.session.list_tools()
                for tool in response.tools:
                    exposed_name = f"{client.client_name}__{tool.name}"
                    self.tool_clients[exposed_name] = (client, tool.name)

                    # המרה דינמית לפורמט הכלים הייעודי והייחודי של קוהיר
                    params = {}
                    if isinstance(tool.inputSchema, dict):
                        properties = tool.inputSchema.get("properties", {})
                        required = tool.inputSchema.get("required", [])
                        for p_name, p_info in properties.items():
                            params[p_name] = {
                                "description": p_info.get("description", ""),
                                "type": p_info.get("type", "str"),
                                "isRequired": p_name in required
                            }

                    available_tools.append({
                        "name": exposed_name,
                        "description": f"[{client.client_name}] {tool.description}",
                        "parameter_definitions": params
                    })
            except Exception as e:
                print(f"Warning: Failed to get tools: {str(e)}")

        return available_tools

    async def process_query(self, query: str) -> str:
        tools = await self.get_available_tools()
        chat_history = []
        final_text = []
        message = query
        tool_results = None

        while True:
            # בניית הבקשה ל-API של קוהיר
            payload = {
                "model": "command-r-08-2024",
                "message": message,
                "chat_history": chat_history,
                "preamble": """
                You are an AI assistant specialized in checking weather in Israel using a browser.
                Your instructions:
                1. Always use Hebrew for city names.
                2. When you have finished extracting the weather information, you MUST call the 'close_weather_browser_israel' tool.
                3. Be concise and accurate.
                """
            }
            
            if tools:
                payload["tools"] = tools
                
            # קוהיר דורשת שליחת תוצאות פונקציות תחת מפתח נפרד
            if tool_results:
                payload["tool_results"] = tool_results

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }

            # פניה אסינכרונית ישירה לשרתים של קוהיר
            response = await self.client.post(
                "https://api.cohere.com/v1/chat",
                json=payload,
                headers=headers
            )

            if response.status_code != 200:
                raise RuntimeError(f"Cohere API Error: {response.status_code} - {response.text}")

            data = response.json()

            # איסוף התשובה מהמודל
            if data.get("text"):
                final_text.append(data["text"])

            # עדכון היסטוריית השיחה להמשך הלולאה
            if "chat_history" in data:
                chat_history = data["chat_history"]
            else:
                chat_history.append({"role": "USER", "message": message})
                chat_history.append({"role": "CHATBOT", "message": data.get("text", "")})

            # אם לא התבקשנו להפעיל כלים נוספים, יוצאים מהלולאה ומחזירים תשובה למשתמש
            if not data.get("tool_calls"):
                break

            tool_results = []
            # בקוהיר, כמשחזירים תוצאות של כלי, ההודעה המרכזית צריכה להיות ריקה
            message = "" 

            for tc in data["tool_calls"]:
                tool_name = tc["name"]
                tool_args = tc.get("parameters", {})

                if tool_name not in self.tool_clients:
                    raise RuntimeError(f"Unknown tool requested by model: {tool_name}")

                client, original_tool_name = self.tool_clients[tool_name]

                # מפעילים את הכלי הלוקאלי (הדפדפן של פליירייט)
                final_text.append(f"\n[ מפעיל את הפונקציה: {tool_name}... ]")
                result = await client.session.call_tool(original_tool_name, tool_args)

                # חילוץ תוצאת הפונקציה לטקסט
                tool_result_text = "\n".join([c.text for c in result.content if hasattr(c, 'type') and c.type == 'text'])

                # עיטוף התוצאה במבנה הייעודי שקוהיר מצפה לו
                tool_results.append({
                    "call": tc,
                    "outputs": [{"result": tool_result_text}]
                })

        return "\n".join(final_text)
    
    async def chat_loop(self):
        print("\nMCP Client Started (Powered Native Cohere API)!")
        print("Type your queries or 'quit' to exit.")
        
        while True:
            try:
                query = input("\nQuery: ").strip()
                if query.lower() == 'quit':
                    break
                
                response = await self.process_query(query)
                print("\n" + response)
                
            except Exception as e:
                print(f"\nchat_loop Error: {str(e)}")
                
    async def cleanup(self):
        for client in reversed(self.mcp_clients):
            await client.cleanup()
        await self.exit_stack.aclose()
        # סגירת החיבור האסינכרוני הראשי
        await self.client.aclose()
        
async def main():
    host = ChatHost()
    try:
        await host.chat_loop()
    finally:
        await host.cleanup()
        
if __name__ == "__main__":
    asyncio.run(main())