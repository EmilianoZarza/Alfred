"""Calendar and Gmail tools for Alfred."""
import asyncio
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from alfred.config.settings import settings

logger = logging.getLogger(__name__)

# Google API scopes
CALENDAR_SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.compose']


class CalendarTools:
    """Google Calendar integration."""
    
    def __init__(self):
        self.credentials_path = settings.data_dir / "credentials.json"
        self.token_path = settings.data_dir / "token_calendar.json"
        self.service = None
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        if not settings.enable_calendar:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_calendar_events",
                    "description": "Obtener eventos del calendario de Google",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "days_ahead": {"type": "integer", "default": 7, "description": "Días hacia adelante a buscar"},
                            "max_results": {"type": "integer", "default": 10, "description": "Máximo número de eventos"}
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_today_events",
                    "description": "Obtener eventos de hoy",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "create_calendar_event",
                    "description": "Crear un evento en el calendario",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "summary": {"type": "string", "description": "Título del evento"},
                            "start_time": {"type": "string", "description": "Inicio (ISO format: 2024-12-25T10:00:00)"},
                            "end_time": {"type": "string", "description": "Fin (ISO format: 2024-12-25T11:00:00)"},
                            "description": {"type": "string", "description": "Descripción opcional"},
                            "location": {"type": "string", "description": "Ubicación opcional"},
                        },
                        "required": ["summary", "start_time", "end_time"],
                    },
                },
            },
        ]
    
    async def _get_service(self):
        """Get authenticated Calendar service."""
        if self.service:
            return self.service
        
        creds = None
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), CALENDAR_SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError("credentials.json no encontrado. Configura OAuth en Google Cloud Console.")
                flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), CALENDAR_SCOPES)
                creds = flow.run_local_server(port=0)
            
            self.token_path.write_text(creds.to_json())
        
        self.service = build('calendar', 'v3', credentials=creds)
        return self.service
    
    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        try:
            if tool_name == "get_calendar_events":
                return await self._get_events(arguments.get("days_ahead", 7), arguments.get("max_results", 10))
            elif tool_name == "get_today_events":
                return await self._get_today_events()
            elif tool_name == "create_calendar_event":
                return await self._create_event(arguments)
            else:
                return f"Herramienta calendario desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Calendar error: {e}")
            return f"Error calendario: {str(e)}"
    
    async def _get_events(self, days_ahead: int, max_results: int) -> str:
        service = await self._get_service()
        now = datetime.utcnow().isoformat() + 'Z'
        end = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + 'Z'
        
        loop = asyncio.get_event_loop()
        events_result = await loop.run_in_executor(
            None,
            lambda: service.events().list(
                calendarId='primary',
                timeMin=now,
                timeMax=end,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
        )
        
        events = events_result.get('items', [])
        if not events:
            return f"No hay eventos en los próximos {days_ahead} días."
        
        lines = [f"Próximos {len(events)} eventos:"]
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            summary = event.get('summary', 'Sin título')
            start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
            lines.append(f"  • {start_dt.strftime('%d/%m %H:%M')} - {summary}")
        
        return "\n".join(lines)
    
    async def _get_today_events(self) -> str:
        return await self._get_events(1, 10)
    
    async def _create_event(self, args: Dict[str, Any]) -> str:
        service = await self._get_service()
        
        event = {
            'summary': args['summary'],
            'start': {'dateTime': args['start_time'], 'timeZone': 'Europe/Madrid'},
            'end': {'dateTime': args['end_time'], 'timeZone': 'Europe/Madrid'},
        }
        if args.get('description'):
            event['description'] = args['description']
        if args.get('location'):
            event['location'] = args['location']
        
        loop = asyncio.get_event_loop()
        created = await loop.run_in_executor(
            None,
            lambda: service.events().insert(calendarId='primary', body=event).execute()
        )
        
        return f"Evento creado: {created.get('htmlLink', 'OK')}"


class GmailTools:
    """Gmail integration."""
    
    def __init__(self):
        self.credentials_path = settings.data_dir / "credentials.json"
        self.token_path = settings.data_dir / "token_gmail.json"
        self.service = None
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        if not settings.enable_gmail:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_gmail_messages",
                    "description": "Obtener correos recientes de Gmail",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "default": "is:unread", "description": "Query de búsqueda Gmail"},
                            "max_results": {"type": "integer", "default": 10, "description": "Máximo correos"}
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "send_gmail",
                    "description": "Enviar un correo (borrador, requiere confirmación)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "to": {"type": "string", "description": "Destinatario"},
                            "subject": {"type": "string", "description": "Asunto"},
                            "body": {"type": "string", "description": "Cuerpo del mensaje"},
                        },
                        "required": ["to", "subject", "body"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_gmail",
                    "description": "Buscar correos en Gmail",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Búsqueda (ej: from:boss subject:reunión)"},
                            "max_results": {"type": "integer", "default": 10},
                        },
                        "required": ["query"],
                    },
                },
            },
        ]
    
    async def _get_service(self):
        """Get authenticated Gmail service."""
        if self.service:
            return self.service
        
        creds = None
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), GMAIL_SCOPES)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError("credentials.json no encontrado. Configura OAuth en Google Cloud Console.")
                flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), GMAIL_SCOPES)
                creds = flow.run_local_server(port=0)
            
            self.token_path.write_text(creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=creds)
        return self.service
    
    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        try:
            if tool_name == "get_gmail_messages":
                return await self._get_messages(arguments.get("query", "is:unread"), arguments.get("max_results", 10))
            elif tool_name == "send_gmail":
                return await self._send_email(arguments)
            elif tool_name == "search_gmail":
                return await self._search_messages(arguments["query"], arguments.get("max_results", 10))
            else:
                return f"Herramienta Gmail desconocida: {tool_name}"
        except Exception as e:
            logger.error(f"Gmail error: {e}")
            return f"Error Gmail: {str(e)}"
    
    async def _get_messages(self, query: str, max_results: int) -> str:
        service = await self._get_service()
        
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
        )
        
        messages = results.get('messages', [])
        if not messages:
            return f"No hay correos para: {query}"
        
        lines = [f"Correos encontrados ({len(messages)}):"]
        for msg in messages[:max_results]:
            msg_detail = await loop.run_in_executor(
                None,
                lambda m=msg: service.users().messages().get(userId='me', id=m['id'], format='metadata', metadataHeaders=['From', 'Subject', 'Date']).execute()
            )
            headers = {h['name']: h['value'] for h in msg_detail.get('payload', {}).get('headers', [])}
            from_addr = headers.get('From', 'Desconocido')
            subject = headers.get('Subject', 'Sin asunto')
            date = headers.get('Date', '')
            lines.append(f"  • {from_addr}: {subject} ({date[:25] if date else ''})")
        
        return "\n".join(lines)
    
    async def _search_messages(self, query: str, max_results: int) -> str:
        return await self._get_messages(query, max_results)
    
    async def _send_email(self, args: Dict[str, Any]) -> str:
        # This creates a draft - actual sending would need user confirmation
        import base64
        from email.mime.text import MIMEText
        
        service = await self._get_service()
        
        message = MIMEText(args['body'])
        message['to'] = args['to']
        message['subject'] = args['subject']
        
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        loop = asyncio.get_event_loop()
        draft = await loop.run_in_executor(
            None,
            lambda: service.users().drafts().create(userId='me', body={'message': {'raw': raw}}).execute()
        )
        
        return f"Borrador creado (no enviado automáticamente). ID: {draft.get('id')}. Ve a Gmail para revisar y enviar."


calendar_tools = CalendarTools()
gmail_tools = GmailTools()