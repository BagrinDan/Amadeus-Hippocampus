from pathlib import Path

from pydantic_settings import BaseSettings

from app.config.base import PROJECT_ROOT, settings_config


class PathsSettings(BaseSettings):
    """Переменные HIPPO_*: где лежат данные Amadeus (промпты, эмоции, память)."""

    model_config = settings_config("HIPPO_")

    data_dir: Path = PROJECT_ROOT / "data"
    system_prompt: str = "system_prompt.md"      # имя файла в system_prompts/
    appraisal_prompt: str = "appraisal_prompt.md"  # промпт оценки фразы, там же

    @property
    def system_prompts_dir(self) -> Path:
        return self.data_dir / "system_prompts"

    @property
    def system_prompt_file(self) -> Path:
        return self.system_prompts_dir / self.system_prompt

    @property
    def appraisal_prompt_file(self) -> Path:
        return self.system_prompts_dir / self.appraisal_prompt

    @property
    def emotions_dir(self) -> Path:
        return self.data_dir / "emotions"

    @property
    def base_emotions_file(self) -> Path:
        return self.emotions_dir / "base_emotions.json"

    @property
    def current_emotions_file(self) -> Path:
        return self.emotions_dir / "current_emotions.json"

    @property
    def memory_dir(self) -> Path:
        return self.data_dir / "memory"
