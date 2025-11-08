import json
import re
from pathlib import Path

from app.logger import get_logger
from app.services.chatwoot_service import ChatwootService

logging = get_logger()


class WhatsAppTemplateManager:
    def __init__(self, file_path: str = "templates.json") -> None:
        self.file_path = Path(file_path)
        self.templates: dict[str, dict] = {}
        self._initialized: bool = False
        self._chatwoot_service = ChatwootService()

    async def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        
        cache_loaded = await self._load_templates()
        
        if not cache_loaded:
            api_loaded = await self._fetch_and_save_templates_from_api()
            if not api_loaded:
                logging.error("Failed to initialize templates from both cache and API")
        
        self._initialized = True

    async def _load_templates(self) -> bool:
        if not self.file_path.exists() or self.file_path.stat().st_size == 0:
            logging.info(f"Cache file not found or empty: {self.file_path}")
            return False
        
        with open(self.file_path, "r", encoding="utf-8") as f:
            self.templates = json.load(f)
        
        logging.info(f"Successfully loaded {len(self.templates)} templates from cache: {self.file_path}")
        return True

    def _save_templates(self) -> bool:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.templates, f, indent=4, ensure_ascii=False)
        
        logging.info(f"Successfully saved {len(self.templates)} templates to cache: {self.file_path}")
        return True

    async def _fetch_and_save_templates_from_api(self) -> bool:
        logging.info("Fetching templates from Chatwoot API")
        
        templates_data = await self._chatwoot_service.get_whatsapp_approved_templates()
        self.templates = self.process_templates_from_chatwoot(templates_data)
        save_success = self._save_templates()
        
        if save_success:
            logging.info(f"Successfully fetched and saved {len(self.templates)} templates from API")
        else:
            logging.error("Failed to save templates to cache after fetching from API")
        
        return save_success

    def transform_template(self, templates_data: list[dict], template_name: str) -> dict | None:
        raw_template = None
        for template in templates_data:
            if template.get("name") == template_name:
                raw_template = template
                break
        
        if not raw_template:
            return None
        
        transformed = {
            "name": raw_template.get("name"),
            "category": raw_template.get("category"),
            "language": raw_template.get("language"),
            "content": "",
            "variables": [],
            "header": None,
            "buttons": []
        }
        
        components = raw_template.get("components", [])
        for component in components:
            component_type = component.get("type")
            
            if component_type == "BODY":
                transformed["content"] = component.get("text", "")
                variable_pattern = r"{{(\d+)}}"
                matches = re.findall(variable_pattern, transformed["content"])
                transformed["variables"] = sorted(set(matches))
            
            elif component_type == "HEADER":
                header_format = component.get("format")
                if header_format in ["TEXT", "IMAGE"]:
                    transformed["header"] = {
                        "type": header_format,
                        "text": component.get("text") if header_format == "TEXT" else None
                    }
            
            elif component_type == "BUTTONS":
                buttons = component.get("buttons", [])
                for button in buttons:
                    transformed["buttons"].append({
                        "type": button.get("type"),
                        "text": button.get("text")
                    })
        
        return transformed

    def process_templates_from_chatwoot(self, templates_data: list[dict]) -> dict[str, dict]:
        processed_templates = {}
        
        for template in templates_data:
            template_name = template.get("name")
            if not template_name:
                continue
            
            transformed = self.transform_template(templates_data, template_name)
            if transformed:
                processed_templates[template_name] = transformed
            else:
                logging.error(f"Failed to transform template '{template_name}'")
        
        logging.info(f"Successfully processed {len(processed_templates)} templates from Chatwoot API")
        return processed_templates

    async def get_template(self, name: str) -> dict | None:
        await self._ensure_initialized()
        return self.templates.get(name)

    async def get_template_content(self, name: str, variables: list[str] | None = None) -> str | None:
        template = await self.get_template(name)
        if not template:
            return None
        
        content = template.get("content", "")
        
        if variables:
            for i, value in enumerate(variables, start=1):
                placeholder = f"{{{{{i}}}}}"
                content = content.replace(placeholder, str(value))
        
        return content

    async def get_template_buttons(self, name: str) -> list[dict]:
        template = await self.get_template(name)
        if not template:
            return []
        
        return template.get("buttons", [])

    async def refresh_templates(self) -> bool:
        logging.info("Manually refreshing templates from API")
        success = await self._fetch_and_save_templates_from_api()
        self._initialized = success
        
        if success:
            logging.info("Templates refreshed successfully")
        else:
            logging.error("Failed to refresh templates from API")
        
        return success