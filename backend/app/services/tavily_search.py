from app.core.config import get_settings
from app.retrieval.embeddings import ProviderConfigurationError
from app.schemas.chat import ExternalSource

class TavilySearchService:
    """Server-side Tavily adapter; only a safe public search query is supplied."""
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.tavily_api_key: raise ProviderConfigurationError("TAVILY_API_KEY is not configured.")
        try:
            from tavily import TavilyClient
        except ImportError as exc:
            raise ProviderConfigurationError("Tavily SDK is not installed.") from exc
        self.client = TavilyClient(api_key=settings.tavily_api_key)
        self.max_results = settings.tavily_max_results
    def search(self, query: str) -> list[ExternalSource]:
        response = self.client.search(query=query, search_depth="advanced", max_results=self.max_results, include_answer=False, include_raw_content=True)
        sources: list[ExternalSource] = []
        for result in response.get("results", []):
            url, title = result.get("url"), result.get("title")
            evidence_text = result.get("raw_content") or result.get("content")
            if not isinstance(url, str) or not isinstance(title, str) or not isinstance(evidence_text, str): continue
            sources.append(ExternalSource(title=title[:500], url=url, excerpt=evidence_text[:12000], score=result.get("score")))
        return sources
