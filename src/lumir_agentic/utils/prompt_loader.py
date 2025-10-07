"""
Prompt Loader Utility for loading and rendering Jinja2 templates
"""
import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, Template
from typing import Dict, Any, Optional


class PromptLoader:
    """Utility class for loading and rendering Jinja2 prompt templates"""
    
    def __init__(self, template_dir: str = None):
        """
        Initialize the PromptLoader
        
        Args:
            template_dir: Directory containing Jinja2 templates. 
                         Defaults to 'prompt' directory in project root.
        """
        if template_dir is None:
            # Get the lumir_agentic package directory (parent of utils)
            current_dir = Path(__file__).parent
            package_root = current_dir.parent
            template_dir = package_root / "prompt"
        
        self.template_dir = Path(template_dir)
        
        # Ensure template directory exists
        if not self.template_dir.exists():
            raise FileNotFoundError(f"Template directory not found: {self.template_dir}")
        
        # Initialize Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
    
    def load_template(self, template_name: str) -> Template:
        """
        Load a Jinja2 template by name
        
        Args:
            template_name: Name of the template file (with or without .j2 extension)
            
        Returns:
            Jinja2 Template object
        """
        # Add .j2 extension if not present
        if not template_name.endswith('.j2'):
            template_name += '.j2'
        
        try:
            return self.env.get_template(template_name)
        except Exception as e:
            raise FileNotFoundError(f"Template '{template_name}' not found in {self.template_dir}: {e}")
    
    def render_template(self, template_name: str, **kwargs) -> str:
        """
        Load and render a template with given variables
        
        Args:
            template_name: Name of the template file
            **kwargs: Variables to pass to the template
            
        Returns:
            Rendered template as string
        """
        template = self.load_template(template_name)
        return template.render(**kwargs)
    
    def list_templates(self) -> list:
        """
        List all available templates in the template directory
        
        Returns:
            List of template filenames
        """
        return [f.name for f in self.template_dir.glob("*.j2")]


# Global instance for easy access
_prompt_loader = None

def get_prompt_loader() -> PromptLoader:
    """Get the global PromptLoader instance"""
    global _prompt_loader
    if _prompt_loader is None:
        _prompt_loader = PromptLoader()
    return _prompt_loader


def render_prompt(template_name: str, **kwargs) -> str:
    """
    Convenience function to render a prompt template
    
    Args:
        template_name: Name of the template file
        **kwargs: Variables to pass to the template
        
    Returns:
        Rendered template as string
    """
    loader = get_prompt_loader()
    return loader.render_template(template_name, **kwargs)