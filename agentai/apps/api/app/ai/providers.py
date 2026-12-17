"""The current template adapter; unsupported providers never silently fall back."""
from typing import Protocol

from app.generation.schemas import GenerationRequest, MockWorksheet
from app.generation.service import generate_preview


class GeneratorProvider(Protocol):
    def generate(self, request: GenerationRequest) -> MockWorksheet: ...


class ProviderUnavailable(Exception):
    pass


class TemplateProvider:
    def generate(self, request: GenerationRequest) -> MockWorksheet:
        return generate_preview(request)


def get_provider(name: str) -> GeneratorProvider:
    if name != "mock":
        raise ProviderUnavailable("Zdalne generowanie nie jest dostępne w Etapie 12a.")
    return TemplateProvider()
