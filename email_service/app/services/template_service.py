import re
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.template import EmailTemplate
from app.schemas.template import TemplateCreate, TemplateUpdate

logger = logging.getLogger(__name__)


class TemplateService:
    def __init__(self, db: Session):
        self.db = db

    def create_template(self, template_data: TemplateCreate) -> EmailTemplate:
        template = EmailTemplate(
            name=template_data.name,
            subject=template_data.subject,
            html_body=template_data.html_body,
            text_body=template_data.text_body,
            description=template_data.description,
        )
        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)
        logger.info(f"Created template: {template.name} (id={template.id})")
        return template

    def get_template(self, template_id: int) -> Optional[EmailTemplate]:
        return self.db.query(EmailTemplate).filter(
            EmailTemplate.id == template_id,
            EmailTemplate.is_active == True
        ).first()

    def get_template_by_name(self, name: str) -> Optional[EmailTemplate]:
        return self.db.query(EmailTemplate).filter(
            EmailTemplate.name == name,
            EmailTemplate.is_active == True
        ).first()

    def list_templates(self, skip: int = 0, limit: int = 100) -> list[EmailTemplate]:
        return self.db.query(EmailTemplate).filter(
            EmailTemplate.is_active == True
        ).offset(skip).limit(limit).all()

    def update_template(self, template_id: int, template_data: TemplateUpdate) -> Optional[EmailTemplate]:
        template = self.get_template(template_id)
        if not template:
            return None

        update_data = template_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(template, field, value)

        self.db.commit()
        self.db.refresh(template)
        logger.info(f"Updated template: {template.name} (id={template.id})")
        return template

    def delete_template(self, template_id: int) -> bool:
        template = self.get_template(template_id)
        if not template:
            return False

        template.is_active = False
        self.db.commit()
        logger.info(f"Deactivated template: {template.name} (id={template.id})")
        return True

    @staticmethod
    def render_template(
        template_str: str,
        variables: dict,
        default_value: str = ""
    ) -> str:
        """
        Render template string with {{variable}} syntax.
        """
        def replace_var(match):
            var_name = match.group(1)
            return str(variables.get(var_name, default_value))

        return re.sub(r'\{\{(\w+)\}\}', replace_var, template_str)

    def render(
        self,
        template_id: int,
        variables: dict
    ) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Render a template with given variables.
        Returns: (subject, html_body, text_body) or (None, None, None) if template not found
        """
        template = self.get_template(template_id)
        if not template:
            return None, None, None

        subject = self.render_template(template.subject, variables)
        html_body = self.render_template(template.html_body, variables)
        text_body = None
        if template.text_body:
            text_body = self.render_template(template.text_body, variables)

        return subject, html_body, text_body

    @staticmethod
    def extract_variables(template_str: str) -> list[str]:
        """Extract all variable names from a template string."""
        return list(set(re.findall(r'\{\{(\w+)\}\}', template_str)))
